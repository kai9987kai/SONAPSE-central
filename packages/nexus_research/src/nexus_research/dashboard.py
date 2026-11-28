"""Local FastAPI Research Observatory dashboard (100% offline-capable)."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse

from nexus_research.analysis import AnalysisEngine
from nexus_research.config import NexusConfig
from nexus_research.resources import ResourceMonitor
from nexus_research.storage import NexusStore

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>NEXUS Research Observatory — SONAPSE & SUPERMIX</title>
  <style>
    :root { --bg:#0b1120; --card:#111827; --border:#1f2937; --text:#e5e7eb; --muted:#9ca3af; --accent:#38bdf8; --ok:#22c55e; --bad:#ef4444; }
    * { box-sizing: border-box; }
    body { margin:0; font-family: system-ui, -apple-system, sans-serif; background:var(--bg); color:var(--text); }
    header { padding:1rem 2rem; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; background:#0f172a; }
    header h1 { margin:0; font-size:1.25rem; color:var(--accent); }
    .controls { display:flex; gap:0.75rem; align-items:center; flex-wrap:wrap; }
    select, input, button { background:#1e293b; color:var(--text); border:1px solid #334155; border-radius:6px; padding:0.4rem 0.65rem; font-size:0.875rem; }
    button { cursor:pointer; background:#0284c7; border-color:#0284c7; font-weight:600; }
    main { padding:1.5rem 2rem; max-width:1400px; margin:0 auto; display:grid; gap:1.25rem; }
    .grid-4 { display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:1rem; }
    .card { background:var(--card); border:1px solid var(--border); border-radius:10px; padding:1rem 1.25rem; }
    .card h2 { margin:0 0 0.75rem 0; font-size:1rem; color:#f8fafc; border-bottom:1px solid var(--border); padding-bottom:0.4rem; }
    .stat-val { font-size:1.6rem; font-weight:700; color:var(--accent); }
    .stat-lbl { font-size:0.8rem; color:var(--muted); }
    table { width:100%; border-collapse:collapse; font-size:0.85rem; }
    th, td { text-align:left; padding:0.45rem 0.5rem; border-bottom:1px solid var(--border); vertical-align:top; }
    th { color:var(--muted); font-weight:600; }
    .badge { display:inline-block; padding:0.15rem 0.45rem; border-radius:999px; font-size:0.75rem; background:#1e293b; border:1px solid #334155; }
    .badge.completed { border-color:var(--ok); color:var(--ok); }
    .badge.failed { border-color:var(--bad); color:var(--bad); }
    .empty { color:var(--muted); font-style:italic; padding:0.5rem 0; }
    code { background:#0f172a; padding:0.1rem 0.35rem; border-radius:4px; font-size:0.8rem; }
  </style>
</head>
<body>
  <header>
    <h1>NEXUS Research Observatory</h1>
    <div class="controls">
      <label>Programme:
        <select id="progFilter" onchange="refreshAll()">
          <option value="all">All</option>
          <option value="sonapse">SONAPSE</option>
          <option value="supermix">SUPERMIX</option>
          <option value="shared">Shared</option>
          <option value="cross_research">Cross-Research</option>
        </select>
      </label>
      <input id="searchBox" type="search" placeholder="Search projects / experiments..." oninput="refreshAll()" />
      <button onclick="refreshAll()">Refresh</button>
    </div>
  </header>
  <main>
    <div class="grid-4" id="summaryCards"></div>
    <div class="card">
      <h2>Experiments &amp; Longitudinal Evidence</h2>
      <div id="experimentsTable"></div>
    </div>
    <div class="card">
      <h2>Project Registry</h2>
      <div id="projectsTable"></div>
    </div>
    <div class="grid-4" style="grid-template-columns:repeat(auto-fit, minmax(380px, 1fr));">
      <div class="card">
        <h2>Mechanisms &amp; Hypotheses</h2>
        <div id="hypothesesList"></div>
      </div>
      <div class="card">
        <h2>Failures &amp; Checkpoints</h2>
        <div id="failuresCheckpoints"></div>
      </div>
    </div>
  </main>
  <script>
    async function fetchJSON(url) {
      const r = await fetch(url);
      return await r.json();
    }
    async function refreshAll() {
      const prog = document.getElementById('progFilter').value;
      const q = document.getElementById('searchBox').value.trim().toLowerCase();
      const [status, exps, projs, hyps, fails, ckpts] = await Promise.all([
        fetchJSON('/api/status'),
        fetchJSON('/api/experiments?programme=' + encodeURIComponent(prog)),
        fetchJSON('/api/projects?programme=' + encodeURIComponent(prog)),
        fetchJSON('/api/hypotheses?programme=' + encodeURIComponent(prog)),
        fetchJSON('/api/failures'),
        fetchJSON('/api/checkpoints?programme=' + encodeURIComponent(prog)),
      ]);
      const res = status.resources;
      document.getElementById('summaryCards').innerHTML = `
        <div class="card"><div class="stat-lbl">Repositories</div><div class="stat-val">${status.counts.projects}</div><div class="stat-lbl">HF Artifacts: ${status.counts.hf_artifacts}</div></div>
        <div class="card"><div class="stat-lbl">Experiments</div><div class="stat-val">${status.counts.experiments}</div><div class="stat-lbl">Checkpoints: ${status.counts.checkpoints}</div></div>
        <div class="card"><div class="stat-lbl">CPU / RAM Avail</div><div class="stat-val">${res.cpu_percent}%</div><div class="stat-lbl">${res.ram_available_gb} GB / ${res.ram_total_gb} GB</div></div>
        <div class="card"><div class="stat-lbl">Disk Free</div><div class="stat-val">${res.disk_free_gb} GB</div><div class="stat-lbl">Pause Flag: ${res.pause_requested}</div></div>
      `;
      const fExps = exps.filter(e => !q || JSON.stringify(e).toLowerCase().includes(q));
      document.getElementById('experimentsTable').innerHTML = fExps.length ? `
        <table><thead><tr><th>ID</th><th>Programme</th><th>Architecture</th><th>Status</th><th>Quality</th><th>Steps</th><th>Metrics</th></tr></thead><tbody>
        ${fExps.slice(0, 40).map(e => `<tr>
          <td><code>${e.experiment_id}</code></td><td>${e.programme}</td><td>${e.architecture_identity}</td>
          <td><span class="badge ${e.status}">${e.status}</span></td><td>${e.evidence_quality}</td><td>${e.training_steps}</td>
          <td><code>${JSON.stringify(e.evaluation_metrics)}</code></td>
        </tr>`).join('')}</tbody></table>` : '<div class="empty">No experiments recorded for this filter.</div>';

      const fProjs = projs.filter(p => !q || JSON.stringify(p).toLowerCase().includes(q));
      document.getElementById('projectsTable').innerHTML = fProjs.length ? `
        <table><thead><tr><th>Name</th><th>Programme</th><th>Disposition</th><th>Language</th><th>Trainable</th></tr></thead><tbody>
        ${fProjs.slice(0, 60).map(p => `<tr>
          <td><a href="${p.canonical_url}" target="_blank" style="color:#38bdf8">${p.name}</a></td>
          <td>${p.programme}</td><td><span class="badge">${p.disposition}</span></td>
          <td>${p.primary_language || '-'}</td><td>${p.trainable}</td>
        </tr>`).join('')}</tbody></table>` : '<div class="empty">No projects discovered yet. Run nexus discover.</div>';

      document.getElementById('hypothesesList').innerHTML = hyps.length ? hyps.map(h =>
        `<div style="margin-bottom:0.75rem"><strong>${h.title}</strong> <span class="badge">${h.confidence}</span><div style="color:#9ca3af;font-size:0.83rem">${h.statement}</div></div>`
      ).join('') : '<div class="empty">No hypotheses generated yet.</div>';

      document.getElementById('failuresCheckpoints').innerHTML = `
        <div><strong>Failures (${fails.length}):</strong> ${fails.slice(0, 8).map(f => `<code>${f.failure_type}</code>`).join(', ') || '<span class="empty">None</span>'}</div>
        <div style="margin-top:0.75rem"><strong>Checkpoints (${ckpts.length}):</strong> ${ckpts.slice(0, 8).map(c => `<div><code>${c.checkpoint_id}</code> (${c.format}, ${c.size_bytes} B)</div>`).join('') || '<div class="empty">None</div>'}</div>
      `;
    }
    refreshAll();
  </script>
</body>
</html>
"""


def create_app(config: Optional[NexusConfig] = None) -> FastAPI:
    cfg = config or NexusConfig.load()
    store = NexusStore(cfg)
    monitor = ResourceMonitor(cfg)
    analysis = AnalysisEngine(cfg, store)

    app = FastAPI(title="NEXUS Research Observatory", version="0.1.0")

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return DASHBOARD_HTML

    @app.get("/api/status")
    def api_status() -> Dict[str, Any]:
        return {
            "resources": monitor.snapshot().to_dict(),
            "counts": {
                "projects": len(store.list_projects()),
                "hf_artifacts": len(store.list_hf_artifacts()),
                "experiments": len(store.list_experiments()),
                "checkpoints": len(store.list_checkpoints()),
                "mechanisms": len(store.list_mechanisms()),
                "hypotheses": len(store.list_hypotheses()),
                "failures": len(store.list_failures()),
                "papers": len(store.list_papers()),
            },
        }

    @app.get("/api/projects")
    def api_projects(programme: str = Query("all")) -> Any:
        return [p.model_dump(mode="json") for p in store.list_projects(programme=programme)]

    @app.get("/api/experiments")
    def api_experiments(programme: str = Query("all")) -> Any:
        return [e.model_dump(mode="json") for e in store.list_experiments(programme=programme)]

    @app.get("/api/experiments/{experiment_id}/curve")
    def api_curve(experiment_id: str) -> Any:
        return store.get_learning_curve(experiment_id)

    @app.get("/api/checkpoints")
    def api_checkpoints(programme: str = Query("all")) -> Any:
        return [c.model_dump(mode="json") for c in store.list_checkpoints(programme=programme)]

    @app.get("/api/hypotheses")
    def api_hypotheses(programme: str = Query("all")) -> Any:
        return [h.model_dump(mode="json") for h in store.list_hypotheses(programme=programme)]

    @app.get("/api/failures")
    def api_failures() -> Any:
        return [f.model_dump(mode="json") for f in store.list_failures()]

    @app.get("/api/analyse")
    def api_analyse(programme: str = Query("all")) -> Any:
        return analysis.analyse_programme(programme)

    return app
