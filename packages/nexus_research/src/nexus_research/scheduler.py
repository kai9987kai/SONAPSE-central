"""Persistent campaign scheduler, longitudinal execution, and resume support."""

from __future__ import annotations

import platform
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from nexus_research.adapters import AdapterRegistry
from nexus_research.checkpoints import CheckpointManager
from nexus_research.config import NexusConfig
from nexus_research.resources import ResourceMonitor
from nexus_research.schemas import (
    EvidenceQuality,
    ExperimentManifest,
    ExperimentStatus,
    FailureRecord,
    Programme,
    RuntimeTier,
    utc_now_iso,
)
from nexus_research.storage import NexusStore


class CampaignScheduler:
    """Sequential, resource-aware, pause/resume-capable experiment scheduler."""

    def __init__(
        self,
        config: NexusConfig,
        store: NexusStore,
        adapters: Optional[AdapterRegistry] = None,
    ) -> None:
        self.config = config
        self.store = store
        self.adapters = adapters or AdapterRegistry()
        self.monitor = ResourceMonitor(config)
        self.checkpoints = CheckpointManager(config, store)

    def create_campaign(
        self,
        programme: str = "all",
        tier: RuntimeTier = RuntimeTier.SMOKE,
        seeds: Optional[List[int]] = None,
        include_discovered_repos: bool = False,
        max_discovered_repos: int = 30,
    ) -> Dict[str, Any]:
        campaign_id = f"camp_{uuid.uuid4().hex[:10]}"
        seed_list = seeds or [42, 137]
        queued_ids: List[str] = []

        specs = self.adapters.list_specs()
        for spec in specs:
            if spec.adapter_name in ("original_repo_python", "playwright_html_lab"):
                continue
            if programme != "all" and spec.programme.value != programme:
                continue
            for seed in seed_list:
                exp_id = f"exp_{spec.programme.value}_{seed}_{uuid.uuid4().hex[:8]}"
                proj_id = (
                    f"github:{self.config.github_owner}/SONAPSE-central"
                    if spec.programme == Programme.SONAPSE
                    else f"github:{self.config.github_owner}/SUPERMIX-central"
                )
                repo_url = (
                    f"https://github.com/{self.config.github_owner}/SONAPSE-central"
                    if spec.programme == Programme.SONAPSE
                    else f"https://github.com/{self.config.github_owner}/SUPERMIX-central"
                )
                exp = ExperimentManifest(
                    experiment_id=exp_id,
                    project_id=proj_id,
                    programme=spec.programme,
                    repository_url=repo_url,
                    adapter_version=spec.adapter_version,
                    protocol="nexus_reference_baseline",
                    hypothesis=f"Controlled {tier.value} baseline of {spec.adapter_name} (seed={seed})",
                    architecture_identity=spec.adapter_name,
                    training_config={"seed": seed, "adapter": spec.adapter_name},
                    random_seed=seed,
                    hardware_info={
                        "platform": platform.platform(),
                        "processor": platform.processor(),
                        "cpu_count": __import__("os").cpu_count(),
                    },
                    status=ExperimentStatus.QUEUED,
                    runtime_tier=tier,
                    computational_budget={"tier": tier.value, "steps": spec.runtime_tier_steps.get(tier.value, 25)},
                    evidence_quality=EvidenceQuality.CONTROLLED_EXPERIMENT,
                )
                self.store.upsert_experiment(exp)
                queued_ids.append(exp_id)

        if include_discovered_repos:
            from nexus_research.audit import _priority_key

            projs = [
                p
                for p in self.store.list_projects(programme=programme)
                if p.adapter_name and (p.adapter_name.startswith("repo_python:") or p.adapter_name.startswith("html_lab:"))
            ]
            projs.sort(key=_priority_key)
            for proj in projs[:max_discovered_repos]:
                is_html = proj.adapter_name.startswith("html_lab:")
                entrypoint = proj.adapter_name.split(":", 1)[1]
                adapter_id = "playwright_html_lab" if is_html else "original_repo_python"
                proto = "original_html_lab" if is_html else "original_repo_script"
                for seed in seed_list[:1]:
                    exp_id = f"orig_{proj.name}_{seed}_{uuid.uuid4().hex[:6]}"
                    exp = ExperimentManifest(
                        experiment_id=exp_id,
                        project_id=proj.project_id,
                        programme=proj.programme,
                        repository_url=proj.canonical_url,
                        git_revision=proj.head_sha,
                        adapter_version="0.2.0",
                        protocol=proto,
                        hypothesis=f"Genuine execution of {proj.name} ({entrypoint})",
                        architecture_identity=proj.name,
                        training_config={
                            "seed": seed,
                            "adapter": adapter_id,
                            "repository_url": proj.canonical_url,
                            "entrypoint": entrypoint,
                        },
                        random_seed=seed,
                        status=ExperimentStatus.QUEUED,
                        runtime_tier=tier,
                        computational_budget={"tier": tier.value},
                        evidence_quality=EvidenceQuality.REPRODUCIBLE_EXPERIMENT,
                    )
                    self.store.upsert_experiment(exp)
                    queued_ids.append(exp_id)

        campaign = {
            "campaign_id": campaign_id,
            "programme": programme,
            "tier": tier.value,
            "status": "created",
            "experiment_ids": queued_ids,
            "created_at": utc_now_iso(),
        }
        self.store.upsert_campaign(campaign_id, programme, "created", campaign, campaign["created_at"])
        return campaign

    def _execute_manifest(
        self,
        exp: ExperimentManifest,
        resume_checkpoint: Optional[Path] = None,
    ) -> ExperimentManifest:
        adapter_name = str(exp.training_config.get("adapter") or exp.architecture_identity)
        adapter = self.adapters.get(adapter_name)
        if adapter is None:
            exp.status = ExperimentStatus.FAILED
            exp.failure_classifications.append("missing_adapter")
            exp.end_timestamp = utc_now_iso()
            self.store.upsert_experiment(exp)
            return exp

        ok, msg = self.monitor.check_preflight()
        if not ok:
            exp.status = ExperimentStatus.PAUSED
            exp.known_limitations.append(f"Paused before run: {msg}")
            self.store.upsert_experiment(exp)
            return exp

        exp.status = ExperimentStatus.RUNNING
        self.store.upsert_experiment(exp)

        work_dir = self.config.workspaces_dir / exp.experiment_id
        work_dir.mkdir(parents=True, exist_ok=True)

        def on_step(step: int, metrics: Dict[str, float], ckpt_path: Optional[Path]) -> None:
            now = utc_now_iso()
            for m_name, m_val in metrics.items():
                self.store.record_learning_point(exp.experiment_id, step, m_name, float(m_val), now)

        try:
            res = adapter.run(
                config=exp.training_config,
                work_dir=work_dir,
                tier=exp.runtime_tier,
                resume_checkpoint=resume_checkpoint,
                step_callback=on_step,
            )
        except Exception as exc:
            exp.status = ExperimentStatus.FAILED
            exp.end_timestamp = utc_now_iso()
            exp.failure_classifications.append("runtime_exception")
            exp.known_limitations.append(str(exc))
            self.store.upsert_experiment(exp)
            self.store.upsert_failure(
                FailureRecord(
                    failure_id=f"fail_{uuid.uuid4().hex[:10]}",
                    experiment_id=exp.experiment_id,
                    project_id=exp.project_id,
                    architecture_identity=exp.architecture_identity,
                    failure_type="runtime_exception",
                    description=str(exc),
                    configuration_factors=exp.training_config,
                    proposed_diagnostic="Inspect adapter logs and dependency versions.",
                )
            )
            return exp

        exp.end_timestamp = utc_now_iso()
        exp.training_steps += res.steps_completed
        if res.git_revision:
            exp.git_revision = res.git_revision
        exp.computational_budget["duration_seconds"] = res.duration_seconds
        exp.evaluation_metrics = res.metrics
        exp.metric_definitions = res.metric_definitions
        exp.sonapse_telemetry = res.sonapse_telemetry
        exp.supermix_telemetry = res.supermix_telemetry

        archived_ok = False
        if res.checkpoint_path and Path(res.checkpoint_path).exists() and res.checkpoint_format:
            ckpt = self.checkpoints.register_checkpoint(
                source_file=Path(res.checkpoint_path),
                experiment_id=exp.experiment_id,
                project_id=exp.project_id,
                programme=exp.programme,
                fmt=res.checkpoint_format,
                retention_tag="final" if res.success else "failure_adjacent",
                step=exp.training_steps,
            )
            exp.checkpoint_refs.append(ckpt.checkpoint_id)
            archived_ok = True

        # Save immutable evidence manifest JSON
        ev_dir = self.config.evidence_dir / exp.programme.value
        ev_dir.mkdir(parents=True, exist_ok=True)
        ev_file = ev_dir / f"{exp.experiment_id}.json"
        exp.raw_artifact_refs.append(str(ev_file))

        if res.success:
            exp.status = ExperimentStatus.COMPLETED
        else:
            exp.status = ExperimentStatus.FAILED
            exp.evidence_quality = EvidenceQuality.NEGATIVE_RESULT
            exp.failure_classifications.append("execution_failure")
            if res.failure_reason:
                exp.known_limitations.append(res.failure_reason)
            self.store.upsert_failure(
                FailureRecord(
                    failure_id=f"fail_{uuid.uuid4().hex[:10]}",
                    experiment_id=exp.experiment_id,
                    project_id=exp.project_id,
                    architecture_identity=exp.architecture_identity,
                    failure_type="execution_failure",
                    description=res.failure_reason or "Unknown failure",
                    configuration_factors=exp.training_config,
                    proposed_diagnostic="Re-run with lower learning rate or smoke budget.",
                )
            )

        self.store.upsert_experiment(exp)
        ev_file.write_text(exp.model_dump_json(indent=2), encoding="utf-8")
        # Manifest is now safely archived in SQLite and data/evidence/; reclaim temp workspace
        self.monitor.safe_cleanup_workspace(work_dir, archived_verified=True)
        return exp

    def start(self, max_experiments: Optional[int] = None, resuming: bool = False) -> List[ExperimentManifest]:
        queued = self.store.list_experiments(status=ExperimentStatus.QUEUED.value)
        paused = self.store.list_experiments(status=ExperimentStatus.PAUSED.value)
        deferred = self.store.list_experiments(status=ExperimentStatus.DEFERRED.value)
        todo = list(reversed(paused)) + list(reversed(queued)) + list(reversed(deferred))
        if max_experiments is not None:
            todo = todo[:max_experiments]

        completed: List[ExperimentManifest] = []
        for exp in todo:
            if self.monitor.is_pause_requested():
                break
            adapter_name = str(exp.training_config.get("adapter") or exp.architecture_identity)
            est_gib = 0.2 if adapter_name in ("original_repo_python", "playwright_html_lab") else 0.02
            ok, msg = self.monitor.check_preflight(required_extra_gib=est_gib, resuming=resuming)
            if not ok:
                # If an oversized experiment cannot fit, defer it and continue checking smaller eligible ones
                if est_gib > 0.05:
                    exp.status = ExperimentStatus.DEFERRED
                    exp.known_limitations.append(f"Deferred due to resource constraint: {msg}")
                    self.store.upsert_experiment(exp)
                    continue
                exp.status = ExperimentStatus.PAUSED
                exp.known_limitations.append(f"Paused: {msg}")
                self.store.upsert_experiment(exp)
                break

            ckpt_path: Optional[Path] = None
            if exp.checkpoint_refs:
                all_ckpts = {c.checkpoint_id: c for c in self.store.list_checkpoints()}
                last_ref = all_ckpts.get(exp.checkpoint_refs[-1])
                if last_ref and last_ref.file_path and Path(last_ref.file_path).exists():
                    ckpt_path = Path(last_ref.file_path)
            done = self._execute_manifest(exp, resume_checkpoint=ckpt_path)
            completed.append(done)
        return completed

    def resume_experiment(self, experiment_id: str, additional_steps: int = 25) -> ExperimentManifest:
        exp = self.store.get_experiment(experiment_id)
        if not exp:
            raise KeyError(f"Experiment not found: {experiment_id}")
        ckpt_path: Optional[Path] = None
        if exp.checkpoint_refs:
            all_ckpts = {c.checkpoint_id: c for c in self.store.list_checkpoints()}
            last_ref = all_ckpts.get(exp.checkpoint_refs[-1])
            if last_ref and Path(last_ref.file_path).exists():
                ckpt_path = Path(last_ref.file_path)
        exp.training_config["steps"] = additional_steps
        return self._execute_manifest(exp, resume_checkpoint=ckpt_path)

    def pause(self) -> Path:
        return self.monitor.request_pause()

    def resume(self) -> List[ExperimentManifest]:
        self.monitor.clear_pause()
        return self.start(resuming=True)

    def stop(self) -> int:
        queued = self.store.list_experiments(status=ExperimentStatus.QUEUED.value)
        for exp in queued:
            exp.status = ExperimentStatus.STOPPED
            self.store.upsert_experiment(exp)
        return len(queued)

    def successive_halving_select(
        self, experiments: List[ExperimentManifest], metric: str, higher_is_better: bool = True, keep_fraction: float = 0.5
    ) -> List[str]:
        scored = [
            (e.experiment_id, e.evaluation_metrics[metric])
            for e in experiments
            if metric in e.evaluation_metrics
        ]
        scored.sort(key=lambda x: x[1], reverse=higher_is_better)
        k = max(1, int(len(scored) * keep_fraction))
        return [eid for eid, _ in scored[:k]]
