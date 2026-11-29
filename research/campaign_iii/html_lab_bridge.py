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
    ap.add_argument("--lab", choices=["twosoma", "oddity", "neuroweave"], required=True)
    ap.add_argument("--seeds", default="")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--timeout", type=int, default=1500)
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=a.repo, text=True).strip()
    if rev != a.pin:
        raise SystemExit(f"revision {rev} != {a.pin}")
    page_path = (a.repo / a.html).resolve()
    html_sha = hashlib.sha256(page_path.read_bytes()).hexdigest()
    from playwright.sync_api import sync_playwright

    errors, t0 = [], time.perf_counter()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto(page_path.as_uri())
        page.wait_for_timeout(1500)
        page.set_default_timeout(a.timeout * 1000)
        if a.lab == "twosoma":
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
    rec = dict(lab=a.lab, repository_revision=rev, html=a.html, html_sha256=html_sha, seeds=a.seeds, seed=a.seed,
               wall_seconds=time.perf_counter() - t0, console_errors=errors[:50], result=result)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(rec, indent=2))
    print(json.dumps({"steps": 0, "native_counter": "browser_lab_evaluation", "errors": len(errors)}))


if __name__ == "__main__":
    main()
