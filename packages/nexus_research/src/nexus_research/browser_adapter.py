"""Playwright-based headless browser adapter for HTML/JS research laboratories."""

from __future__ import annotations

import functools
import http.server
import json
import socketserver
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from nexus_research.acquisition import RepoAcquisitionManager
from nexus_research.adapters import AdapterRunResult, AdapterSpec, BaseAdapter, StepCallback
from nexus_research.config import NexusConfig
from nexus_research.schemas import Programme, RuntimeTier


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


class PlaywrightHTMLAdapter(BaseAdapter):
    """Executes standalone HTML/JS research laboratories in headless Chromium via local HTTP."""

    spec = AdapterSpec(
        adapter_name="playwright_html_lab",
        adapter_version="0.1.0",
        programme=Programme.SHARED,
        supported_protocols=["smoke", "pilot", "extended"],
        entry_points=["index.html"],
        metric_mappings={
            "console_errors": "Count of uncaught browser/JS errors during run (0 is clean).",
            "dom_telemetry_count": "Number of numeric telemetry values extracted from DOM/bridge.",
            "has_research_bridge": "1.0 if JS research bridge API detected, 0.0 if visual/DOM-only.",
        },
        supports_checkpoint=True,
        supports_resume=False,
        estimated_ram_mb=384,
    )

    def __init__(self, config: Optional[NexusConfig] = None) -> None:
        self.config = config or NexusConfig.load()

    def run(
        self,
        config: Dict[str, Any],
        work_dir: Path,
        tier: RuntimeTier = RuntimeTier.SMOKE,
        resume_checkpoint: Optional[Path] = None,
        step_callback: Optional[StepCallback] = None,
    ) -> AdapterRunResult:
        from playwright.sync_api import sync_playwright

        t0 = time.perf_counter()
        seed = int(config.get("seed", 42))
        html_rel = str(config.get("entrypoint", "index.html"))
        local_dir = config.get("local_dir")
        git_sha: Optional[str] = None

        if local_dir:
            serve_root = Path(local_dir)
        else:
            repo_url = str(config["repository_url"])
            serve_root = work_dir / "repo"
            acq = RepoAcquisitionManager(self.config)
            git_sha, msg = acq.acquire_selective(repo_url, serve_root)
            if not git_sha:
                return AdapterRunResult(
                    success=False,
                    steps_completed=0,
                    duration_seconds=round(time.perf_counter() - t0, 3),
                    failure_reason=f"Selective acquisition failed: {msg}",
                )

        target_html = serve_root / html_rel
        if not target_html.exists():
            return AdapterRunResult(
                success=False,
                steps_completed=0,
                git_revision=git_sha,
                duration_seconds=round(time.perf_counter() - t0, 3),
                failure_reason=f"HTML entrypoint not found: {html_rel}",
            )

        handler = functools.partial(_QuietHandler, directory=str(serve_root))
        httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
        port = httpd.server_address[1]
        srv_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        srv_thread.start()

        console_logs: List[str] = []
        page_errors: List[str] = []
        metrics: Dict[str, float] = {}
        snap_file = self.config.evidence_dir / "snapshots" / f"{work_dir.name}.png"
        snap_file.parent.mkdir(parents=True, exist_ok=True)

        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(headless=True)
                page = browser.new_page(viewport={"width": 1280, "height": 800})
                page.on("console", lambda msg: console_logs.append(f"[{msg.type}] {msg.text}"))
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                url = f"http://127.0.0.1:{port}/{html_rel}"
                page.goto(url, wait_until="domcontentloaded", timeout=20000)
                page.wait_for_timeout(800)

                # Probe for native or NEXUS JS research bridge
                bridge_info = page.evaluate(
                    """(seed) => {
                        const hasNative = typeof window.initialise === 'function' || typeof window.step === 'function' || typeof window.getMetrics === 'function';
                        if (typeof window.reset === 'function') { try { window.reset(seed); } catch(e) {} }
                        if (typeof window.initialise === 'function') { try { window.initialise({seed}); } catch(e) {} }
                        if (typeof window.step === 'function') { try { window.step(10); } catch(e) {} }
                        let bridgeMetrics = {};
                        if (typeof window.getMetrics === 'function') {
                            try { bridgeMetrics = window.getMetrics() || {}; } catch(e) {}
                        }
                        let state = null;
                        if (typeof window.exportCheckpoint === 'function') {
                            try { state = window.exportCheckpoint(); } catch(e) {}
                        }
                        const canvases = document.querySelectorAll('canvas').length;
                        const svgs = document.querySelectorAll('svg').length;
                        const bodyText = (document.body && document.body.innerText || '').slice(0, 1500);
                        return { hasNative, bridgeMetrics, state, canvases, svgs, bodyText };
                    }""",
                    seed,
                )

                # If no native bridge, wait briefly for animation/simulation ticks & try clicking Run/Start
                if not bridge_info.get("hasNative"):
                    for label in ("Start", "Run", "Simulate", "Play", "Step"):
                        btn = page.locator(f"button:has-text('{label}')")
                        if btn.count() > 0:
                            try:
                                btn.first.click(timeout=1000)
                                break
                            except Exception:
                                pass
                    page.wait_for_timeout(1200 if tier == RuntimeTier.SMOKE else 3000)

                # Extract scientific telemetry from DOM text (key: value / key = value) after simulation steps
                dom_data = page.evaluate(
                    """() => {
                        const text = (document.body && document.body.innerText) || '';
                        const pairs = {};
                        const re = /([A-Za-z][A-Za-z0-9_\\s\\-]{2,28})\\s*[:=]\\s*([-+]?\\d+(?:\\.\\d+)?)/g;
                        let m;
                        while ((m = re.exec(text)) !== null) {
                            const k = m[1].trim().toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');
                            const v = parseFloat(m[2]);
                            if (k && Number.isFinite(v) && Object.keys(pairs).length < 40) {
                                pairs[k] = v;
                            }
                        }
                        return pairs;
                    }"""
                )
                page.screenshot(path=str(snap_file))
                browser.close()
        except Exception as exc:
            httpd.shutdown()
            httpd.server_close()
            return AdapterRunResult(
                success=False,
                steps_completed=0,
                git_revision=git_sha,
                duration_seconds=round(time.perf_counter() - t0, 3),
                failure_reason=f"Playwright execution error: {exc}",
            )

        httpd.shutdown()
        httpd.server_close()

        has_bridge = bool(bridge_info.get("hasNative"))
        for k, v in (dom_data or {}).items():
            if isinstance(v, (int, float)):
                metrics[f"sim_{k}"] = float(v)
        for k, v in (bridge_info.get("bridgeMetrics") or {}).items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                metrics[str(k)] = float(v)

        metrics["has_research_bridge"] = 1.0 if has_bridge else 0.0
        metrics["canvas_count"] = float(bridge_info.get("canvases", 0))
        metrics["svg_count"] = float(bridge_info.get("svgs", 0))
        metrics["console_errors"] = float(len(page_errors))

        ckpt_file: Optional[Path] = None
        if bridge_info.get("state") is not None:
            ckpt_file = work_dir / "browser_checkpoint.json"
            work_dir.mkdir(parents=True, exist_ok=True)
            ckpt_file.write_text(json.dumps(bridge_info["state"], indent=2), encoding="utf-8")

        return AdapterRunResult(
            success=len(page_errors) == 0,
            steps_completed=10 if has_bridge else 1,
            duration_seconds=round(time.perf_counter() - t0, 3),
            git_revision=git_sha,
            metrics=metrics,
            metric_definitions=self.spec.metric_mappings,
            checkpoint_path=str(ckpt_file) if ckpt_file else None,
            checkpoint_format="json" if ckpt_file else None,
            failure_reason="; ".join(page_errors[:3]) if page_errors else None,
            stdout_tail="\n".join(console_logs[-10:]),
        )
