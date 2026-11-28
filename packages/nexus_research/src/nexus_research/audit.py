"""Deep source auditing, mechanism discovery, and historical evidence recovery."""

from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from nexus_research.checkpoints import CheckpointManager
from nexus_research.config import (
    SONAPSE_INTERNAL_MODULES,
    SUPERMIX_MODEL_FAMILIES,
    NexusConfig,
)
from nexus_research.resources import ResourceMonitor
from nexus_research.schemas import (
    EvidenceQuality,
    ExperimentManifest,
    ExperimentStatus,
    MechanismRecord,
    PaperRecord,
    Programme,
    ProjectRecord,
    RepoDisposition,
    utc_now_iso,
)
from nexus_research.security import sha256_file, sha256_json
from nexus_research.storage import NexusStore

MECHANISM_PATTERNS: Dict[str, Tuple[str, Programme, str]] = {
    "mech_stdp_hebbian": ("STDP & Hebbian Plasticity", Programme.SONAPSE, "Spike-timing-dependent or Hebbian local synaptic weight adaptation."),
    "mech_homeostatic_scaling": ("Homeostatic Synaptic Scaling", Programme.SONAPSE, "Activity-dependent gain/threshold regulation preventing runaway excitation or silence."),
    "mech_structural_pruning": ("Structural Pruning & Neurogenesis", Programme.SONAPSE, "Dynamic synapse/neuron elimination and regrowth during development."),
    "mech_dual_soma_dendrite": ("Dual-Soma / Multi-Compartment Dendrites", Programme.SONAPSE, "Multi-compartment soma/dendrite integration for local temporal buffering."),
    "mech_axonal_graft": ("Neural & Axonal Grafting", Programme.SONAPSE, "Cross-network or cross-connectome grafting of neural sub-circuits."),
    "mech_neuromodulation": ("Neuromodulatory Gating", Programme.SONAPSE, "Global/regional modulatory signals (dopamine/serotonin/ACh analogues) regulating plasticity."),
    "mech_neural_oscillation": ("Neural Oscillations & Synchrony", Programme.SONAPSE, "Rhythmic/spectral phase coupling and population synchronisation."),
    "mech_computational_imagination": ("Computational Imagination & Rollout", Programme.SONAPSE, "Internal generative simulation / dream / oneiric rollout for planning."),
    "mech_connectome_scx": ("Connectome Exchange (SCX)", Programme.SONAPSE, "Portable connectome serialisation and structural lineage exchange."),
    "mech_morphogenesis": ("Developmental Morphogenesis", Programme.SONAPSE, "Self-organising developmental growth rules for neural topology."),
    "mech_metabolic_constraint": ("Metabolic / Energy Virtualisation", Programme.SONAPSE, "Energy-budgeted neural computation and metabolic homeostasis."),
    "mech_moe_routing": ("Mixture-of-Experts (MoE) Routing", Programme.SUPERMIX, "Sparse or soft gating across specialist sub-networks."),
    "mech_model_distillation": ("Knowledge Distillation & Grafting", Programme.SUPERMIX, "Transferring representations from teacher/specialist models into compact targets."),
    "mech_continual_replay": ("Continual Learning & Experience Replay", Programme.SHARED, "Mitigating catastrophic forgetting via replay, EWC, or tethered retention."),
    "mech_failure_guided": ("Failure-Guided / Antipode Learning", Programme.SUPERMIX, "Using correlated errors, negative results, and adversarial diagnostics to guide updates."),
    "mech_evolutionary_search": ("Neuroevolution & Genetic Search", Programme.SHARED, "Population-based evolutionary optimisation of weights or topologies."),
    "mech_causal_trace": ("Causal Tracing & Faultline Diagnostics", Programme.SHARED, "Intervention-based causal attribution and fault localisation."),
    "mech_multimodal_fusion": ("Multimodal Representation Fusion", Programme.SUPERMIX, "Cross-modal alignment and fusion across vision/text/sequence specialists."),
}

MECHANISM_KEYWORDS: Dict[str, List[str]] = {
    "mech_stdp_hebbian": ["stdp", "hebbian", "spike_timing", "oja"],
    "mech_homeostatic_scaling": ["homeosta", "firing_rate_target", "intrinsic_plasticity"],
    "mech_structural_pruning": ["prune", "pruning", "neurogenesis", "synaptogenesis", "regrow"],
    "mech_dual_soma_dendrite": ["dual_soma", "two_soma", "dendrit", "compartment"],
    "mech_axonal_graft": ["graft", "neurograft", "tether", "splice"],
    "mech_neuromodulation": ["neuromodul", "dopamine", "serotonin", "acetylcholine", "noradrenaline"],
    "mech_neural_oscillation": ["oscillat", "synchron", "theta", "gamma", "spectral", "phase_lock"],
    "mech_computational_imagination": ["imagin", "oneiris", "dream", "morpheus", "world_model", "rollout"],
    "mech_connectome_scx": ["scx", "connectome", "synapse_atlas"],
    "mech_morphogenesis": ["morphogen", "fractal", "developmental"],
    "mech_metabolic_constraint": ["metabolic", "atp", "energy_budget", "mvm"],
    "mech_moe_routing": ["mixture_of_experts", "moe", "router", "gating", "expert_"],
    "mech_model_distillation": ["distill", "teacher", "student", "mimomix"],
    "mech_continual_replay": ["continual", "forgetting", "replay", "ewc", "mnemorph"],
    "mech_failure_guided": ["antipode", "failure_guided", "hard_negative", "counterexample"],
    "mech_evolutionary_search": ["evolution", "genetic", "mutate", "crossover", "fitness", "population"],
    "mech_causal_trace": ["causal", "faultline", "crosswire", "counterfactual", "ablation"],
    "mech_multimodal_fusion": ["multimodal", "vision_encoder", "cross_attention", "fusion"],
}


def _priority_key(proj: ProjectRecord) -> Tuple[int, int, str]:
    prog_rank = {"sonapse": 0, "supermix": 1, "shared": 2}.get(proj.programme.value, 3)
    disp_rank = 0 if proj.disposition == RepoDisposition.CORE_RESEARCH else (
        1 if proj.disposition in (RepoDisposition.RELATED_RESEARCH, RepoDisposition.SHARED_RESEARCH, RepoDisposition.TRAINABLE_EXPERIMENT) else 2
    )
    return (disp_rank, prog_rank, proj.name.lower())


class AuditEngine:
    """Audits discovered repositories, discovers mechanisms, and recovers historical evidence."""

    def __init__(self, config: NexusConfig, store: NexusStore) -> None:
        self.config = config
        self.store = store
        self.monitor = ResourceMonitor(config)
        self.checkpoints = CheckpointManager(config, store)

    def _shallow_clone(self, url: str, dest: Path) -> Tuple[Optional[str], str]:
        import os

        if dest.exists():
            self.monitor.safe_cleanup_workspace(dest, archived_verified=True)
        env = os.environ.copy()
        env["GIT_LFS_SKIP_SMUDGE"] = "1"
        env["GIT_TERMINAL_PROMPT"] = "0"
        try:
            res = subprocess.run(
                ["git", "clone", "--depth", "1", "--single-branch", url, str(dest)],
                env=env,
                capture_output=True,
                text=True,
                timeout=90,
                check=False,
            )
        except subprocess.TimeoutExpired:
            if dest.exists():
                self.monitor.safe_cleanup_workspace(dest, archived_verified=True)
            return None, "git clone timed out after 90s (large repository assets)"
        if res.returncode != 0:
            return None, (res.stderr.strip() or "git clone failed")[:200]
        sha_res = subprocess.run(
            ["git", "-C", str(dest), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
        if sha_res.returncode != 0:
            return None, "empty repository (no HEAD commit)"
        return sha_res.stdout.strip(), "ok"

    def inspect_local_repo(self, repo_dir: Path, proj: ProjectRecord) -> Dict[str, Any]:
        """Inspect a cloned repository for architecture, mechanisms, entrypoints, checkpoints, and papers."""
        py_files = [p for p in repo_dir.rglob("*.py") if ".git" not in p.parts]
        js_files = [p for p in repo_dir.rglob("*.js") if ".git" not in p.parts and "node_modules" not in p.parts]
        html_files = [p for p in repo_dir.rglob("*.html") if ".git" not in p.parts]
        json_files = [p for p in repo_dir.rglob("*.json") if ".git" not in p.parts]
        csv_files = [p for p in repo_dir.rglob("*.csv") if ".git" not in p.parts]
        md_files = [p for p in repo_dir.rglob("*.md") if ".git" not in p.parts]
        ckpt_files = [
            p
            for ext in ("*.safetensors", "*.pt", "*.pth", "*.npz", "*.scx", "*.onnx")
            for p in repo_dir.rglob(ext)
            if ".git" not in p.parts
        ]

        # Extract nn.Module / class names and text corpus for mechanism detection
        classes: List[str] = []
        text_chunks: List[str] = []
        for p in md_files[:8] + py_files[:25] + js_files[:10]:
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")[:8000]
                text_chunks.append(txt)
                if p.suffix == ".py":
                    classes.extend(re.findall(r"^class\s+([A-Za-z0-9_]+)\s*[\(:]", txt, flags=re.MULTILINE))
            except OSError:
                pass
        corpus = ("\n".join(text_chunks) + f"\n{proj.name}\n{proj.description or ''}").lower()

        found_modules = [m for m in SONAPSE_INTERNAL_MODULES if m.lower() in corpus]
        found_families = [f for f in SUPERMIX_MODEL_FAMILIES if f.lower() in corpus]

        discovered_mechs: List[str] = []
        for mech_id, kw_list in MECHANISM_KEYWORDS.items():
            if any(kw in corpus for kw in kw_list):
                discovered_mechs.append(mech_id)
                name, prog, desc = MECHANISM_PATTERNS[mech_id]
                existing = {m.mechanism_id: m for m in self.store.list_mechanisms()}.get(mech_id)
                orig = sorted(set((existing.originating_projects if existing else []) + [proj.name]))
                refs = sorted(set((existing.implementation_refs if existing else []) + [proj.canonical_url]))
                self.store.upsert_mechanism(
                    MechanismRecord(
                        mechanism_id=mech_id,
                        name=name,
                        programme=prog,
                        description=desc,
                        originating_projects=orig[:30],
                        implementation_refs=refs[:30],
                        scientific_confidence="preliminary",
                    )
                )

        # Detect runnable Python entrypoints
        priority_names = ("main.py", "train.py", "run.py", "experiment.py", "eval.py", "benchmark.py", "simulate.py", "cli.py")
        entrypoints: List[str] = []
        for p in py_files:
            rel = str(p.relative_to(repo_dir)).replace("\\", "/")
            if p.name in priority_names:
                entrypoints.insert(0, rel)
            else:
                try:
                    head = p.read_text(encoding="utf-8", errors="ignore")[:12000]
                    if 'if __name__ == "__main__"' in head or "if __name__ == '__main__'" in head:
                        entrypoints.append(rel)
                except OSError:
                    pass

        # Determine actual architecture summary
        if py_files and classes:
            arch = f"Python ({len(py_files)} files; classes: {', '.join(classes[:5])})"
        elif py_files:
            arch = f"Python ({len(py_files)} files)"
        elif html_files or js_files:
            arch = f"Web/JS Simulation ({len(html_files)} HTML, {len(js_files)} JS)"
        elif md_files:
            arch = f"Documentation/Design ({len(md_files)} Markdown)"
        else:
            arch = "Empty or minimal repository"

        # Register papers/technical docs
        papers_found = 0
        for md in md_files:
            if any(k in md.name.lower() for k in ("paper", "report", "whitepaper", "architecture", "spec")) and md.stat().st_size > 400:
                txt = md.read_text(encoding="utf-8", errors="ignore")
                self.store.upsert_paper(
                    PaperRecord(
                        paper_id=f"paper_{proj.name}_{sha256_file(md)[:8]}",
                        title=f"{proj.name}: {md.name}",
                        programme=proj.programme,
                        epistemic_status="engineering_abstraction",
                        abstract=txt[:300].replace("\n", " "),
                        file_path=str(md.relative_to(repo_dir)),
                        source_url=f"{proj.canonical_url}/blob/{proj.default_branch}/{md.relative_to(repo_dir).as_posix()}",
                        limitations=["Recovered repository documentation; claims require experimental verification."],
                    )
                )
                papers_found += 1

        # Register small checkpoints (< 20 MB) safely
        ckpts_registered: List[str] = []
        for ck in ckpt_files:
            if ck.stat().st_size <= 20 * 1024 * 1024:
                ext = ck.suffix.lower().lstrip(".")
                fmt = "torch_weights_only" if ext in ("pt", "pth") else ext
                cm = self.checkpoints.register_checkpoint(
                    source_file=ck,
                    experiment_id=f"hist_ckpt_{proj.name}",
                    project_id=proj.project_id,
                    programme=proj.programme,
                    fmt=fmt,
                    retention_tag="historical",
                )
                ckpts_registered.append(cm.checkpoint_id)

        return {
            "project_id": proj.project_id,
            "architecture": arch,
            "py_count": len(py_files),
            "js_html_count": len(js_files) + len(html_files),
            "json_count": len(json_files),
            "csv_count": len(csv_files),
            "md_count": len(md_files),
            "embedded_modules": found_modules,
            "model_families": found_families,
            "mechanisms": discovered_mechs,
            "entrypoints": entrypoints[:10],
            "html_labs": [str(p.relative_to(repo_dir)).replace("\\", "/") for p in html_files[:5]],
            "checkpoints_discovered": ckpts_registered,
            "papers_recovered": papers_found,
            "has_requirements": (repo_dir / "requirements.txt").exists() or (repo_dir / "pyproject.toml").exists(),
        }

    def audit_programme(
        self,
        programme: str = "all",
        max_repos: Optional[int] = None,
        import_evidence: bool = True,
    ) -> List[Dict[str, Any]]:
        """Sequentially audit all relevant repositories (core SONAPSE/SUPERMIX first)."""
        projects = self.store.list_projects(programme=programme)
        candidates = [
            p
            for p in projects
            if p.programme != Programme.UNRELATED
            and p.disposition != RepoDisposition.INACCESSIBLE
        ]
        candidates.sort(key=_priority_key)
        if max_repos is not None:
            candidates = candidates[:max_repos]

        coverage_path = self.config.registry_dir / "coverage_details.json"
        existing_cov: Dict[str, Any] = {}
        if coverage_path.exists():
            try:
                existing_cov = json.loads(coverage_path.read_text(encoding="utf-8"))
            except Exception:
                existing_cov = {}

        results: List[Dict[str, Any]] = []
        for proj in candidates:
            ok, msg = self.monitor.check_preflight()
            if not ok:
                results.append({"project_id": proj.project_id, "status": f"aborted: {msg}"})
                break

            ws = self.config.workspaces_dir / f"audit_{proj.name}"
            head_sha, clone_msg = self._shallow_clone(proj.canonical_url, ws)
            if not head_sha:
                rec = {
                    "project_id": proj.project_id,
                    "name": proj.name,
                    "canonical_url": proj.canonical_url,
                    "programme": proj.programme.value,
                    "disposition": proj.disposition.value,
                    "head_sha": None,
                    "architecture": "Inaccessible or empty repository",
                    "mechanisms": [],
                    "entrypoints": [],
                    "checkpoints_discovered": [],
                    "imported_evidence": 0,
                    "adapter_available": False,
                    "blocker": clone_msg,
                    "audited_at": utc_now_iso(),
                }
                existing_cov[proj.project_id] = rec
                results.append(rec)
                coverage_path.write_text(json.dumps(existing_cov, indent=2), encoding="utf-8")
                if ws.exists():
                    self.monitor.safe_cleanup_workspace(ws, archived_verified=True)
                continue

            info = self.inspect_local_repo(ws, proj)
            proj.head_sha = head_sha
            proj.embedded_modules = sorted(set(proj.embedded_modules + info["embedded_modules"]))
            proj.model_families = sorted(set(proj.model_families + info["model_families"]))
            if info["entrypoints"]:
                proj.adapter_name = f"repo_python:{info['entrypoints'][0]}"
                proj.trainable = True
            elif info["html_labs"]:
                proj.adapter_name = f"html_lab:{info['html_labs'][0]}"
            proj.updated_at = utc_now_iso()
            self.store.upsert_project(proj)

            imported = []
            if import_evidence:
                imported = self.import_history_from_dir(
                    ws,
                    project_id=proj.project_id,
                    programme=proj.programme,
                    repository_url=proj.canonical_url,
                    git_revision=head_sha,
                )

            self.monitor.safe_cleanup_workspace(ws, archived_verified=True)

            rec = {
                "project_id": proj.project_id,
                "name": proj.name,
                "canonical_url": proj.canonical_url,
                "programme": proj.programme.value,
                "disposition": proj.disposition.value,
                "head_sha": head_sha,
                "architecture": info["architecture"],
                "mechanisms": info["mechanisms"],
                "embedded_modules": info["embedded_modules"],
                "model_families": info["model_families"],
                "entrypoints": info["entrypoints"],
                "html_labs": info["html_labs"],
                "checkpoints_discovered": info["checkpoints_discovered"],
                "papers_recovered": info["papers_recovered"],
                "imported_evidence": len(imported),
                "adapter_available": bool(info["entrypoints"]),
                "blocker": None if info["entrypoints"] else ("Web/HTML lab only" if info["html_labs"] else "No automated Python entrypoint detected"),
                "audited_at": utc_now_iso(),
            }
            existing_cov[proj.project_id] = rec
            results.append(rec)
            coverage_path.write_text(json.dumps(existing_cov, indent=2), encoding="utf-8")

        return results

    def import_history_from_dir(
        self,
        source_dir: Path,
        project_id: str = "historical:local",
        programme: Programme = Programme.SHARED,
        repository_url: str = "local://archive",
        git_revision: Optional[str] = None,
    ) -> List[ExperimentManifest]:
        """Recover historical JSON/JSONL/CSV experimental artifacts without mutating originals."""
        imported: List[ExperimentManifest] = []
        raw_dest = self.config.evidence_dir / "raw" / project_id.replace(":", "_").replace("/", "_")
        raw_dest.mkdir(parents=True, exist_ok=True)

        candidates = list(source_dir.rglob("*.json")) + list(source_dir.rglob("*.jsonl")) + list(source_dir.rglob("*.csv"))
        for path in candidates:
            if ".git" in path.parts or "node_modules" in path.parts:
                continue
            name_low = path.name.lower()
            if not any(k in name_low for k in ("result", "metric", "eval", "bench", "history", "experiment", "summary", "log", "score", "train")):
                continue
            if path.stat().st_size > 10 * 1024 * 1024:
                continue

            metrics: Dict[str, float] = {}
            limitations = ["Imported from historical repository artifact; original seed/config may be incomplete."]
            if path.suffix.lower() == ".json":
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except Exception:
                    continue
                if isinstance(data, dict):
                    for k, v in data.items():
                        if isinstance(v, (int, float)) and not isinstance(v, bool):
                            metrics[str(k)] = float(v)
            elif path.suffix.lower() == ".jsonl":
                try:
                    lines = [ln.strip() for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
                    if lines:
                        last = json.loads(lines[-1])
                        if isinstance(last, dict):
                            for k, v in last.items():
                                if isinstance(v, (int, float)) and not isinstance(v, bool):
                                    metrics[str(k)] = float(v)
                except Exception:
                    continue
            elif path.suffix.lower() == ".csv":
                try:
                    with path.open("r", encoding="utf-8", errors="ignore") as f:
                        rows = list(csv.DictReader(f))
                    if rows:
                        last = rows[-1]
                        for k, v in last.items():
                            try:
                                if v is not None and v != "":
                                    metrics[str(k)] = float(v)
                            except ValueError:
                                pass
                except Exception:
                    continue

            if not metrics:
                continue

            file_hash = sha256_file(path)
            copied = raw_dest / f"{file_hash[:10]}_{path.name}"
            if not copied.exists():
                shutil.copy2(path, copied)

            is_negative = any(w in name_low for w in ("fail", "negative", "regress", "crash"))
            quality = EvidenceQuality.NEGATIVE_RESULT if is_negative else EvidenceQuality.RAW_EXPERIMENTAL_ARTIFACT
            exp = ExperimentManifest(
                experiment_id=f"hist_{file_hash[:12]}",
                project_id=project_id,
                programme=programme,
                repository_url=repository_url,
                git_revision=git_revision,
                protocol="historical_import",
                architecture_identity=project_id.split("/")[-1],
                status=ExperimentStatus.FAILED if is_negative else ExperimentStatus.COMPLETED,
                evaluation_metrics=metrics,
                raw_artifact_refs=[str(copied)],
                known_limitations=limitations,
                evidence_quality=quality,
            )
            if self.store.find_duplicate_experiment(exp):
                continue
            self.store.upsert_experiment(exp)
            imported.append(exp)
        return imported

    def verify_archive(self) -> Dict[str, Any]:
        experiments = self.store.list_experiments()
        valid = 0
        invalid: List[str] = []
        for exp in experiments:
            expected = sha256_json(exp.model_dump(mode="json", exclude={"integrity_hash"}))
            if exp.integrity_hash == expected:
                valid += 1
            else:
                invalid.append(exp.experiment_id)
        return {"total_experiments": len(experiments), "valid": valid, "invalid": invalid}
