"""Scientific paper, report, and reproducibility appendix generation."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Dict, List

from nexus_research.analysis import AnalysisEngine
from nexus_research.config import NexusConfig
from nexus_research.schemas import PaperRecord, Programme, utc_now_iso
from nexus_research.storage import NexusStore


class PublicationManager:
    """Produces evidence-linked scientific reports in Markdown, HTML, and LaTeX."""

    def __init__(self, config: NexusConfig, store: NexusStore) -> None:
        self.config = config
        self.store = store
        self.analysis = AnalysisEngine(config, store)

    def generate_report(self, programme: str = "all") -> Dict[str, Path]:
        self.config.ensure_dirs()
        stats = self.analysis.analyse_programme(programme)
        exps = self.store.list_experiments(programme=programme)
        hyps = self.store.list_hypotheses(programme=programme)
        failures = self.store.list_failures()

        lines: List[str] = [
            f"# NEXUS Scientific Report — Programme: `{programme}`",
            "",
            f"- **Generated:** `{utc_now_iso()}`",
            f"- **Epistemic classification:** `preliminary_finding` (computational abstractions; not biological/clinical claims)",
            f"- **Total experiments:** {stats['total_experiments']} (Completed: {stats['completed']}, Failed: {stats['failed']})",
            "",
            "## 1. Methods & Reproducibility",
            "",
            "All experiments were executed under controlled sequential resource limits with SHA-256 verified manifests.",
            "",
            "## 2. Quantitative Results",
            "",
        ]
        if stats["metrics"]:
            lines.extend(["| Metric | N | Mean | Std | 95% CI |", "|---|---|---|---|---|"])
            for m, d in sorted(stats["metrics"].items()):
                lines.append(f"| `{m}` | {d['n']} | {d['mean']} | {d['std']} | {d['ci95']} |")
        else:
            lines.append("_No completed metric observations recorded yet._")

        lines.extend(["", "## 3. Supporting Experiment IDs", ""])
        for e in exps[:20]:
            lines.append(
                f"- `{e.experiment_id}` | `{e.programme.value}` | `{e.status.value}` | quality=`{e.evidence_quality.value}` | metrics={e.evaluation_metrics}"
            )

        lines.extend(["", "## 4. Failures & Negative Results", ""])
        if failures:
            for f in failures[:15]:
                lines.append(f"- `{f.failure_id}` (`{f.failure_type}` on `{f.experiment_id}`): {f.description}")
        else:
            lines.append("- No failures recorded.")

        lines.extend(["", "## 5. Generated Hypotheses", ""])
        if hyps:
            for h in hyps:
                lines.append(f"- **{h.title}** (`{h.hypothesis_id}`, confidence=`{h.confidence}`): {h.statement}")
        else:
            lines.append("- No hypotheses generated yet.")

        lines.extend(
            [
                "",
                "## 6. Known Limitations",
                "",
                "- CPU-first bounded budgets may not reflect large-scale GPU convergence.",
                "- Synthetic benchmarks are engineering abstractions and do not establish biological fidelity or AGI.",
                "- Historical imported artifacts may lack original random seeds or full environment snapshots.",
            ]
        )

        md_text = "\n".join(lines) + "\n"
        md_path = self.config.reports_dir / f"SCIENTIFIC_REPORT_{programme}.md"
        md_path.write_text(md_text, encoding="utf-8")

        html_path = self.config.reports_dir / f"SCIENTIFIC_REPORT_{programme}.html"
        html_path.write_text(
            f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>NEXUS Report ({programme})</title>"
            f"<style>body{{font-family:system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;line-height:1.5}}"
            f"table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #cbd5e1;padding:0.4rem 0.6rem;text-align:left}}"
            f"code{{background:#f1f5f9;padding:0.1rem 0.3rem;border-radius:4px}}</style></head>"
            f"<body><pre style='white-space:pre-wrap;font-family:inherit'>{md_text}</pre></body></html>",
            encoding="utf-8",
        )

        tex_path = self.config.reports_dir / f"SCIENTIFIC_REPORT_{programme}.tex"
        tex_path.write_text(
            "\\documentclass{article}\n\\usepackage[utf8]{inputenc}\n"
            f"\\title{{NEXUS Scientific Report: {programme}}}\n\\begin{{document}}\n\\maketitle\n"
            f"Total experiments: {stats['total_experiments']}, Completed: {stats['completed']}, Failed: {stats['failed']}.\n"
            "\\end{document}\n",
            encoding="utf-8",
        )

        prog_enum = Programme(programme) if programme in {p.value for p in Programme} else Programme.CROSS_RESEARCH
        paper = PaperRecord(
            paper_id=f"paper_{programme}_{uuid.uuid4().hex[:8]}",
            title=f"NEXUS Scientific Report ({programme})",
            programme=prog_enum,
            epistemic_status="preliminary_finding",
            abstract=f"Automated evidence synthesis for programme `{programme}` across {stats['total_experiments']} experiments.",
            file_path=str(md_path),
            supporting_experiment_ids=[e.experiment_id for e in exps[:20]],
            limitations=["CPU-first bounded budgets", "Computational abstractions only"],
        )
        self.store.upsert_paper(paper)
        return {"markdown": md_path, "html": html_path, "latex": tex_path}

    def generate_full_coverage_report(self, hf_synced: bool = False) -> Dict[str, Path]:
        """Generate the complete 11-column coverage report across all relevant repositories."""
        import csv
        import json

        self.config.ensure_dirs()
        cov_path = self.config.registry_dir / "coverage_details.json"
        cov_data: Dict[str, Any] = json.loads(cov_path.read_text(encoding="utf-8")) if cov_path.exists() else {}

        projects = [p for p in self.store.list_projects() if p.programme != Programme.UNRELATED]
        exps_by_proj: Dict[str, List[Any]] = {}
        for e in self.store.list_experiments():
            exps_by_proj.setdefault(e.project_id, []).append(e)

        rows: List[Dict[str, str]] = []
        for p in projects:
            info = cov_data.get(p.project_id, {})
            p_exps = exps_by_proj.get(p.project_id, [])
            orig_exps = [e for e in p_exps if e.protocol == "original_repo_script"]
            hist_exps = [e for e in p_exps if e.protocol == "historical_import"]
            ref_exps = [e for e in p_exps if e.protocol == "nexus_reference_baseline"]

            if orig_exps:
                latest = orig_exps[0]
                exec_status = f"original_repo:{latest.status.value}"
                dur = latest.computational_budget.get("duration_seconds", 0.0)
                dur_steps = f"{dur}s / {latest.training_steps} steps"
            elif ref_exps:
                latest = ref_exps[0]
                exec_status = f"nexus_baseline:{latest.status.value}"
                dur = latest.computational_budget.get("duration_seconds", 0.0)
                dur_steps = f"{dur}s / {latest.training_steps} steps"
            else:
                exec_status = "not_run"
                dur_steps = "-"

            mechs = ", ".join(info.get("mechanisms", [])) or "-"
            ckpts = ", ".join(info.get("checkpoints_discovered", [])) or "-"
            adapter_str = p.adapter_name or ("none" if not info.get("adapter_available") else "repo_python")
            blocker = info.get("blocker") or ("None" if p.adapter_name else "Not yet audited")
            future_req = "Ready for extended/longitudinal runs" if (p.adapter_name and p.adapter_name.startswith("repo_python:")) else (
                "Browser/headless lab adapter needed" if (p.adapter_name and p.adapter_name.startswith("html_lab:")) else "Needs custom adapter or entrypoint"
            )

            rows.append({
                "repository_url": p.canonical_url,
                "programme": p.programme.value,
                "actual_architecture": str(info.get("architecture", "Pending audit")),
                "research_mechanisms": mechs,
                "historical_evidence_recovered": f"{len(hist_exps)} artifacts, {info.get('papers_recovered', 0)} docs",
                "checkpoints_discovered": ckpts,
                "adapter_availability": adapter_str,
                "experiment_execution_status": exec_status,
                "training_duration_and_steps": dur_steps,
                "evidence_upload_status": "synced_to_hf" if hf_synced else "local_only",
                "known_blockers": str(blocker),
                "future_experiment_requirements": future_req,
            })

        csv_path = self.config.registry_dir / "full_portfolio_coverage.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            if rows:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)

        md_lines = [
            "# NEXUS Full Portfolio Coverage Report",
            "",
            f"Generated: `{utc_now_iso()}` | Relevant repositories covered: **{len(rows)}**",
            "",
            "> Original repository experiments (`original_repo:*`) are explicitly distinguished from NEXUS reference baselines (`nexus_baseline:*`).",
            "",
            "| Repository | Programme | Architecture | Mechanisms | Historical Evidence | Checkpoints | Adapter | Execution Status | Duration / Steps | Upload | Blockers | Future Requirements |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        for r in rows:
            name = r["repository_url"].split("/")[-1]
            md_lines.append(
                f"| [{name}]({r['repository_url']}) | `{r['programme']}` | {r['actual_architecture']} | {r['research_mechanisms']} | "
                f"{r['historical_evidence_recovered']} | {r['checkpoints_discovered']} | `{r['adapter_availability']}` | "
                f"`{r['experiment_execution_status']}` | {r['training_duration_and_steps']} | `{r['evidence_upload_status']}` | "
                f"{r['known_blockers']} | {r['future_experiment_requirements']} |"
            )

        md_path = self.config.reports_dir / "FULL_PORTFOLIO_COVERAGE.md"
        md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
        return {"markdown": md_path, "csv": csv_path}
