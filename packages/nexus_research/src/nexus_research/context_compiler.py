"""Research Context Compiler for AI coding and research agents."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from nexus_research.analysis import AnalysisEngine
from nexus_research.config import NexusConfig
from nexus_research.schemas import ExperimentStatus, utc_now_iso
from nexus_research.storage import NexusStore


class ContextCompiler:
    """Compiles token-budgeted, provenance-preserving research context packages."""

    def __init__(self, config: NexusConfig, store: NexusStore) -> None:
        self.config = config
        self.store = store
        self.analysis = AnalysisEngine(config, store)

    def export_context(
        self,
        programme: str = "all",
        topic: Optional[str] = None,
        include_negative_results: bool = True,
        for_project: Optional[str] = None,
        fmt: str = "markdown",
        max_tokens: int = 8000,
    ) -> Path:
        self.config.ensure_dirs()
        projects = self.store.list_projects(programme=programme)
        experiments = self.store.list_experiments(programme=programme)
        mechanisms = self.store.list_mechanisms(programme=programme)
        hypotheses = self.store.list_hypotheses(programme=programme)
        failures = self.store.list_failures() if include_negative_results else []
        checkpoints = self.store.list_checkpoints(programme=programme)

        if topic:
            t_low = topic.lower()
            projects = [
                p for p in projects if t_low in p.name.lower() or t_low in (p.description or "").lower() or t_low in " ".join(p.matched_keywords).lower()
            ] or projects[:10]
            mechanisms = [
                m for m in mechanisms if t_low in m.name.lower() or t_low in m.description.lower()
            ] or mechanisms

        if not include_negative_results:
            experiments = [e for e in experiments if e.status != ExperimentStatus.FAILED]

        synthesis = self.analysis.synthesize_cross_research() if (for_project == "omnis-prime" or programme == "all") else {}

        failed_experiments = [e for e in experiments if e.status == ExperimentStatus.FAILED]
        package: Dict[str, Any] = {
            "generated_at": utc_now_iso(),
            "programme": programme,
            "topic": topic,
            "for_project": for_project,
            "include_negative_results": include_negative_results,
            "executive_summary": {
                "projects_count": len(projects),
                "experiments_count": len(experiments),
                "failed_experiments_count": len(failed_experiments),
                "failure_records_count": len(failures),
                "mechanisms_count": len(mechanisms),
                "hypotheses_count": len(hypotheses),
                "checkpoints_count": len(checkpoints),
            },
            "projects": [p.model_dump(mode="json") for p in projects[:40]],
            "mechanisms": [m.model_dump(mode="json") for m in mechanisms[:30]],
            "experiments": [e.model_dump(mode="json") for e in experiments[:30]],
            "failures": [f.model_dump(mode="json") for f in failures[:20]],
            "hypotheses": [h.model_dump(mode="json") for h in hypotheses[:20]],
            "checkpoints": [c.model_dump(mode="json") for c in checkpoints[:20]],
            "cross_programme_synthesis": synthesis,
        }

        slug = f"{programme}_{for_project or topic or 'general'}".replace("/", "_")

        if fmt == "json":
            out = self.config.contexts_dir / f"context_{slug}.json"
            out.write_text(json.dumps(package, indent=2), encoding="utf-8")
            return out

        if fmt == "jsonl":
            out = self.config.contexts_dir / f"context_{slug}.jsonl"
            with out.open("w", encoding="utf-8") as f:
                for section in ("projects", "mechanisms", "experiments", "failures", "hypotheses"):
                    for item in package[section]:
                        f.write(json.dumps({"section": section, "record": item}) + "\n")
            return out

        # Build token-budgeted markdown (~4 chars per token)
        char_budget = max_tokens * 4
        md_lines = [
            f"# NEXUS Research Context Package (`{slug}`)",
            f"Generated: `{package['generated_at']}` | Target: `{for_project or programme}`",
            "",
            "## Executive Summary",
            f"- Projects: {len(projects)} | Experiments: {len(experiments)} (Failed: {len(failed_experiments)}) | Failure Diagnostics: {len(failures)} | Mechanisms: {len(mechanisms)}",
            "",
            "## Key Mechanisms",
        ]
        for m in mechanisms[:15]:
            md_lines.append(f"- **{m.name}** (`{m.mechanism_id}`, confidence=`{m.scientific_confidence}`): {m.description}")

        md_lines.extend(["", "## Experiment Evidence (with Provenance)"])
        for e in experiments[:20]:
            md_lines.append(
                f"- `{e.experiment_id}` [{e.status.value} / {e.evidence_quality.value}] "
                f"arch=`{e.architecture_identity}` seed=`{e.random_seed}` metrics={e.evaluation_metrics} "
                f"src=`{e.repository_url}`"
            )

        if include_negative_results and failures:
            md_lines.extend(["", "## Failures & Negative Results"])
            for fl in failures[:15]:
                md_lines.append(f"- `{fl.failure_type}` in `{fl.experiment_id}`: {fl.description}")

        if hypotheses:
            md_lines.extend(["", "## Active Hypotheses"])
            for h in hypotheses[:10]:
                md_lines.append(f"- `{h.hypothesis_id}`: {h.statement} (supporting={h.supporting_experiment_ids[:5]})")

        if synthesis:
            md_lines.extend(["", "## OMNIS-PRIME Cross-Programme Synthesis", json.dumps(synthesis.get("omnis_prime_readiness", {}), indent=2)])

        md_text = "\n".join(md_lines)
        if len(md_text) > char_budget:
            md_text = md_text[: char_budget - 60] + "\n\n[Truncated to fit token budget.]\n"

        md_path = self.config.contexts_dir / f"context_{slug}.md"
        md_path.write_text(md_text, encoding="utf-8")

        if fmt == "zip":
            zip_path = self.config.contexts_dir / f"context_{slug}.zip"
            json_path = self.config.contexts_dir / f"context_{slug}.json"
            json_path.write_text(json.dumps(package, indent=2), encoding="utf-8")
            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.write(md_path, arcname=md_path.name)
                zf.write(json_path, arcname=json_path.name)
            return zip_path

        return md_path
