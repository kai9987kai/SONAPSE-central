"""Campaign III research bridge for browser laboratories (headless Chromium via Playwright).

Loads the pinned lab HTML from file://, never edits it, and calls only the lab's own experiment code:
  twosoma    : the page's global `evaluateSeed(seed, currentConfig())` on a seed list (4 architectures,
               held-out accuracy, stress/OOD accuracy, learning) -- the same function its Run button uses.
  oddity     : `window.oddityTest.runBatch()` (paired fixed vs grafted agents, its own t-interval) after
               setting the page's seed field; reads the batch rows and stats it renders.
  neuroweave : clicks the lab's own "replicate" (8 paired seeds) and "topology assay" buttons after setting
               its base seed; reads the result tables it renders.
Records page console errors, the HTML SHA-256 and the repository commit. Canvas/DOM counts are NOT outcomes.
"""
import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--pin", required=True)
    ap.add_argument("--html", required=True, help="repo-relative page")
    ap.add_argument("--lab", choices=["twosoma", "oddity", "neuroweave", "fractal", "expr"], required=True)
    ap.add_argument("--seeds", default="")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--timeout", type=int, default=1500)
    ap.add_argument("--worlds", type=int, default=10)
    ap.add_argument("--world-offset", type=int, default=0, help="fractal: first world index (C-III used 0-9)")
    ap.add_argument("--step-clicks", type=int, default=300, help="fractal: Step clicks at speed 5 (= 5 agent ticks each)")
    ap.add_argument("--setup", default="", help="expr mode: JS run once after load (calls the lab's own function)")
    ap.add_argument("--wait", default="", help="expr mode: JS boolean expression polled until true")
    ap.add_argument("--collect", default="", help="expr mode: JS expression whose JSON value is the result")
    ap.add_argument("--serve", action="store_true", help="serve the repo over local HTTP (ES-module pages cannot load from file://)")
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=a.repo, text=True).strip()
    if rev != a.pin:
        raise SystemExit(f"revision {rev} != {a.pin}")
    page_path = (a.repo / a.html).resolve()
    html_sha = hashlib.sha256(page_path.read_bytes()).hexdigest()
    from playwright.sync_api import sync_playwright

    url = page_path.as_uri()
    server = None
    if a.serve:
        import functools, http.server, threading
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(a.repo.resolve()))
        handler.log_message = lambda *args, **kw: None
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_address[1]}/{a.html}"
    errors, t0 = [], time.perf_counter()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto(url)
        page.wait_for_timeout(1500)
        page.set_default_timeout(a.timeout * 1000)
        if a.lab == "expr":
            # Generic mode: invoke the lab's own experiment function, wait for its own completion signal, read its own result.
            if a.setup:
                page.evaluate(f"() => {{ {a.setup} }}")
            if a.wait:
                page.wait_for_function(f"() => Boolean({a.wait})", polling=500, timeout=a.timeout * 1000)
            result = page.evaluate(f"() => JSON.parse(JSON.stringify({a.collect}))")
        elif a.lab == "twosoma":
            seeds = [int(s) for s in a.seeds.split(",")]
            result = page.evaluate("""async (seeds) => {
                const cfg = currentConfig(); const out = [];
                for (const s of seeds) { const r = evaluateSeed(s, cfg); const row = {seed: s};
                    for (const arch of ARCH) row[arch.id] = {heldOut: r[arch.id].accuracy, ood: r[arch.id].stress, learning: r[arch.id].learning};
                    out.push(row); await new Promise(res => setTimeout(res, 0)); }
                return {cfg, architectures: ARCH.map(x => x.id), rows: out}; }""", seeds)
        elif a.lab == "oddity":
            page.fill("#seed", str(a.seed))
            page.dispatch_event("#seed", "change")
            page.evaluate("() => window.oddityTest.runBatch()")
            result = page.evaluate("""() => ({stats: document.getElementById('benchStats')?.innerText || '',
                rows: [...document.querySelectorAll('#batchRows tr')].map(tr => [...tr.cells].map(c => c.innerText))})""")
        elif a.lab == "fractal":
            # Arms differ ONLY in the lab's own controls; worlds are the lab's deterministic reseed sequence.
            arms = {"default": {}, "no_plasticity": {"plasticity": "0"}, "random_topology": {"topology": "random"}}
            rows = []
            for k in range(a.world_offset, a.world_offset + a.worlds):
                for arm, ctl in arms.items():
                    page.goto(page_path.as_uri())
                    page.wait_for_timeout(600)
                    page.evaluate("""([ctl, k]) => {
                        const set = (id, v) => { const el = document.getElementById(id); el.value = v;
                            el.dispatchEvent(new Event('input')); el.dispatchEvent(new Event('change')); };
                        for (const [id, v] of Object.entries(ctl)) set(id, v);
                        set('speed', '5');
                        if (k === 0) document.getElementById('reset').click();
                        for (let i = 0; i < k; i++) document.getElementById('reseed').click(); }""", [ctl, k])
                    m = page.evaluate("""(n) => { for (let i = 0; i < n; i++) document.getElementById('step').click();
                        const t = id => document.getElementById(id).textContent;
                        return {steps: t('steps'), gathered: t('gathered'), found: t('found'), energy: t('energy'),
                                reward: t('reward'), survival: t('survival'), coverage: t('coverage'),
                                plasticUpdates: t('plasticUpdates'), distance: t('distance'), collisions: t('collisions'), velocity: t('velocity'), worldTag: t('worldTag'), status: t('status')}; }""", a.step_clicks)
                    rows.append(dict(world=k, arm=arm, controls=ctl, **m))
            result = {"arms": arms, "worlds": a.worlds, "step_clicks": a.step_clicks, "rows": rows}
        else:
            page.evaluate("(s) => { const el = document.getElementById('seed') || document.querySelector('[id*=seed]'); if (el) { el.value = s; el.dispatchEvent(new Event('input')); el.dispatchEvent(new Event('change')); } }", str(a.seed))
            out = {}
            for btn, status, rows in (("replicateBtn", "repStatus", "repRows"), ("topologyAssayBtn", "topoStatus", "topoRows")):
                # The assay buttons live on a hidden tab; invoke the button's own click handler directly.
                page.evaluate(f"() => document.getElementById('{btn}').click()")
                page.wait_for_timeout(500)
                page.wait_for_function(f"() => !document.getElementById('{btn}').disabled", timeout=a.timeout * 1000)
                out[btn] = page.evaluate(f"""() => ({{status: document.getElementById('{status}').innerText,
                    rows: [...document.querySelectorAll('#{rows} tr')].map(tr => [...tr.cells].map(c => c.innerText))}})""")
            result = out
        browser.close()
    if server:
        server.shutdown()
    rec = dict(lab=a.lab, repository_revision=rev, html=a.html, html_sha256=html_sha, seeds=a.seeds, seed=a.seed,
               wall_seconds=time.perf_counter() - t0, console_errors=errors[:50], result=result)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(rec, indent=2))
    print(json.dumps({"steps": 0, "native_counter": "browser_lab_evaluation", "errors": len(errors)}))


if __name__ == "__main__":
    main()
