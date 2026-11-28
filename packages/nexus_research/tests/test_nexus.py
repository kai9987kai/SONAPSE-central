"""Comprehensive automated validation for NEXUS, SONAPSE-CENTRAL, and SUPERMIX-CENTRAL."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any, Dict, List
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from nexus_research.adapters import AdapterRegistry, BaseAdapter, AdapterRunResult, AdapterSpec
from nexus_research.analysis import AnalysisEngine
from nexus_research.audit import AuditEngine
from nexus_research.checkpoints import CheckpointManager
from nexus_research.config import HF_PROVISION_REPOS, NexusConfig
from nexus_research.context_compiler import ContextCompiler
from nexus_research.dashboard import create_app
from nexus_research.discovery import DiscoveryEngine
from nexus_research.hf_sync import HuggingFaceManager
from nexus_research.publications import PublicationManager
from nexus_research.resources import ResourceMonitor
from nexus_research.scheduler import CampaignScheduler
from nexus_research.schemas import Programme, RepoDisposition, RuntimeTier
from nexus_research.security import SecurityError, safe_extract_zip, safe_resolve, scan_text_for_secrets
from nexus_research.storage import NexusStore


@pytest.fixture()
def tmp_nexus(tmp_path: Path) -> tuple[NexusConfig, NexusStore]:
    cfg = NexusConfig(root_dir=tmp_path)
    cfg.ensure_dirs()
    store = NexusStore(cfg)
    return cfg, store


def test_central_programmes_register_without_circular_deps(tmp_nexus: tuple[NexusConfig, NexusStore]) -> None:
    cfg, store = tmp_nexus
    from sonapse_central.programme import register_sonapse_programme
    from supermix_central.programme import register_supermix_programme

    n_son = register_sonapse_programme(cfg)
    n_sup = register_supermix_programme(cfg)
    assert n_son >= 4
    assert n_sup >= 3
    assert len(store.list_mechanisms(Programme.SONAPSE.value)) == n_son
    assert len(store.list_mechanisms(Programme.SUPERMIX.value)) == n_sup


def test_hf_provisioning_idempotent_and_private_default(tmp_nexus: tuple[NexusConfig, NexusStore]) -> None:
    cfg, _ = tmp_nexus
    mock_api = MagicMock()
    mock_api.whoami.return_value = {"name": "Kai9987kai"}
    mock_api.file_exists.return_value = False

    mgr = HuggingFaceManager(cfg, api=mock_api)
    res = mgr.provision_repositories(dry_run=False)
    assert len(res) == len(HF_PROVISION_REPOS)
    assert all(r["private"] is True for r in res)
    assert mock_api.create_repo.call_count == len(HF_PROVISION_REPOS)

    # Public without review must be blocked
    with pytest.raises(RuntimeError):
        mgr.provision_repositories(dry_run=False, private=False)


def test_github_discovery_pagination_and_classification(
    tmp_nexus: tuple[NexusConfig, NexusStore], monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg, store = tmp_nexus
    eng = DiscoveryEngine(cfg, store)

    page1 = [
        {"name": "Sonapse-LAB", "owner": {"login": "kai9987kai"}, "html_url": "https://github.com/kai9987kai/Sonapse-LAB", "description": "Connectome lab", "topics": [], "archived": False, "fork": False, "private": False, "default_branch": "main", "language": "Python"},
        {"name": "BrandNew-Neuro-Repo", "owner": {"login": "kai9987kai"}, "html_url": "https://github.com/kai9987kai/BrandNew-Neuro-Repo", "description": "New neural experiment", "topics": ["neural"], "archived": False, "fork": False, "private": False, "default_branch": "main", "language": "Python"},
    ]
    page2 = [
        {"name": "Supermix-Tether", "owner": {"login": "kai9987kai"}, "html_url": "https://github.com/kai9987kai/Supermix-Tether", "description": "ML model tether", "topics": [], "archived": False, "fork": False, "private": False, "default_branch": "main", "language": "Python"},
        {"name": "random-dotfiles", "owner": {"login": "kai9987kai"}, "html_url": "https://github.com/kai9987kai/random-dotfiles", "description": "shell config", "topics": [], "archived": False, "fork": False, "private": False, "default_branch": "main", "language": "Shell"},
    ]

    class FakeResp:
        def __init__(self, data: Any, next_url: str | None = None) -> None:
            self._data = data
            self.status_code = 200
            self.links = {"next": {"url": next_url}} if next_url else {}

        def raise_for_status(self) -> None:
            return None

        def json(self) -> Any:
            return self._data

    def fake_get(url: str, **kwargs: Any) -> FakeResp:
        if "page=2" in url:
            return FakeResp(page2, None)
        if "/user" in url and "/users/" not in url and "/user/" not in url:
            return FakeResp({"login": "other"})
        return FakeResp(page1, "https://api.github.com/users/kai9987kai/repos?page=2")

    monkeypatch.setattr("requests.get", fake_get)
    records = eng.discover_github("kai9987kai")
    by_name = {r.name: r for r in records}

    assert by_name["Sonapse-LAB"].programme == Programme.SONAPSE
    assert by_name["Supermix-Tether"].programme == Programme.SUPERMIX
    assert by_name["BrandNew-Neuro-Repo"].disposition == RepoDisposition.PENDING_INSPECTION
    assert by_name["random-dotfiles"].disposition == RepoDisposition.UNRELATED
    assert (cfg.registry_dir / "projects.parquet").exists()
    assert (cfg.registry_dir / "pending_repositories.json").exists()
    assert (cfg.reports_dir / "REPOSITORY_AUDIT.md").exists()


def test_historical_import_and_dedup(tmp_nexus: tuple[NexusConfig, NexusStore], tmp_path: Path) -> None:
    cfg, store = tmp_nexus
    hist_dir = tmp_path / "legacy_repo"
    hist_dir.mkdir()
    (hist_dir / "eval_results.json").write_text(json.dumps({"accuracy": 0.88, "loss": 0.31}), encoding="utf-8")

    aud = AuditEngine(cfg, store)
    first = aud.import_history_from_dir(hist_dir, project_id="github:kai9987kai/Legacy")
    second = aud.import_history_from_dir(hist_dir, project_id="github:kai9987kai/Legacy")
    assert len(first) == 1
    assert len(second) == 0  # duplicate suppressed
    assert aud.verify_archive()["invalid"] == []


def test_genuine_sonapse_and_supermix_execution_resume_and_failure(tmp_nexus: tuple[NexusConfig, NexusStore]) -> None:
    cfg, store = tmp_nexus
    cfg.resource_profile.minimum_free_disk_gb = 0.1  # allow test even on tight CI disks
    sched = CampaignScheduler(cfg, store)

    camp = sched.create_campaign(programme="all", tier=RuntimeTier.SMOKE, seeds=[42])
    assert len(camp["experiment_ids"]) == 2

    # Pause & resume check
    sched.pause()
    assert sched.start() == []
    done = sched.resume()
    assert len(done) == 2
    assert all(e.status.value == "completed" for e in done)

    # Resume an existing experiment from its checkpoint
    sonapse_exp = next(e for e in done if e.programme == Programme.SONAPSE)
    resumed = sched.resume_experiment(sonapse_exp.experiment_id, additional_steps=10)
    assert resumed.training_steps > 25

    # Verify checkpoints
    cm = CheckpointManager(cfg, store)
    ver = cm.verify_all()
    assert ver["verified"] >= 2
    assert ver["failed"] == []

    # Failure preservation test
    class FailingAdapter(BaseAdapter):
        spec = AdapterSpec(adapter_name="always_fail", programme=Programme.SUPERMIX)

        def run(self, config, work_dir, tier=RuntimeTier.SMOKE, resume_checkpoint=None, step_callback=None):
            return AdapterRunResult(success=False, steps_completed=3, failure_reason="Simulated NaN divergence")

    sched.adapters.register(FailingAdapter())
    from nexus_research.schemas import ExperimentManifest

    fail_exp = ExperimentManifest(
        experiment_id="exp_fail_test",
        project_id="github:kai9987kai/SUPERMIX-ANTIPODE",
        programme=Programme.SUPERMIX,
        repository_url="https://github.com/kai9987kai/SUPERMIX-ANTIPODE",
        architecture_identity="always_fail",
        training_config={"adapter": "always_fail"},
    )
    store.upsert_experiment(fail_exp)
    out = sched._execute_manifest(fail_exp)
    assert out.status.value == "failed"
    assert len(store.list_failures()) >= 1


def test_storage_protection_and_security(tmp_nexus: tuple[NexusConfig, NexusStore], tmp_path: Path) -> None:
    cfg, _ = tmp_nexus
    mon = ResourceMonitor(cfg)
    ws = cfg.workspaces_dir / "unarchived_ws"
    ws.mkdir(parents=True)
    (ws / "important.json").write_text("{}", encoding="utf-8")

    ok, _ = mon.safe_cleanup_workspace(ws, archived_verified=False)
    assert ok is False
    assert ws.exists()

    # Path traversal & ZipSlip
    with pytest.raises(SecurityError):
        safe_resolve(tmp_path, "../../etc/passwd")

    bad_zip = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("../../evil.txt", "boom")
    with pytest.raises(SecurityError):
        safe_extract_zip(bad_zip, tmp_path / "extract")

    # Secret scanner
    assert scan_text_for_secrets("token = hf_abcdefghijklmnopqrstuvwxyz1234")


def test_analysis_publications_context_and_dashboard(tmp_nexus: tuple[NexusConfig, NexusStore]) -> None:
    cfg, store = tmp_nexus
    cfg.resource_profile.minimum_free_disk_gb = 0.1
    sched = CampaignScheduler(cfg, store)
    sched.create_campaign(programme="all", tier=RuntimeTier.SMOKE, seeds=[1, 2])
    sched.start()

    ana = AnalysisEngine(cfg, store)
    hyps = ana.generate_hypotheses()
    assert len(hyps) >= 2
    cross = ana.synthesize_cross_research()
    assert "omnis_prime_readiness" in cross

    # Comparable-metric guard
    son = store.list_experiments(Programme.SONAPSE.value)
    sup = store.list_experiments(Programme.SUPERMIX.value)
    comp = ana.compare_groups(son, son, "memory_retention_score")
    assert comp["comparable"] is True
    incomp = ana.compare_groups(son, sup, "memory_retention_score")
    assert incomp["comparable"] is False

    # Publications & Context Compiler
    pubs = PublicationManager(cfg, store).generate_report("all")
    assert pubs["markdown"].exists()
    ctx_path = ContextCompiler(cfg, store).export_context(
        programme="all", include_negative_results=True, for_project="omnis-prime", fmt="markdown"
    )
    assert ctx_path.exists()
    assert "exp_" in ctx_path.read_text(encoding="utf-8")

    # Dashboard API
    client = TestClient(create_app(cfg))
    r = client.get("/api/status")
    assert r.status_code == 200
    assert r.json()["counts"]["experiments"] == 4


def test_tiered_storage_remote_ref_lazy_acquire_and_recovery(
    tmp_nexus: tuple[NexusConfig, NexusStore], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from nexus_research.schemas import StorageTier
    from nexus_research.storage_tiers import StorageManager

    cfg, store = tmp_nexus
    cm = CheckpointManager(cfg, store)

    # 1. Remote-reference-only registration (no local file)
    ref = cm.register_remote_reference(
        checkpoint_id="ckpt_remote_only_1",
        experiment_id="exp_remote_1",
        project_id="github:kai9987kai/Supermix-Tether",
        programme=Programme.SUPERMIX,
        fmt="safetensors",
        sha256="abc123",
        size_bytes=1024,
        hf_repo_id="Kai9987kai/SUPERMIX-CHECKPOINTS",
        remote_path="tether/model.safetensors",
    )
    assert ref.local_available is False
    assert cm.verify_all()["remote_references"] == 1
    arts = store.list_artifacts(tier=StorageTier.COLD.value)
    assert len(arts) == 1

    # 2. Lazy acquisition (mock hf_hub_download)
    fake_dl = tmp_path / "downloaded.safetensors"
    fake_dl.write_bytes(b"weights")
    monkeypatch.setattr("nexus_research.checkpoints.hf_hub_download", lambda **kwargs: str(fake_dl))
    cfg.resource_profile.minimum_free_disk_gb = 0.1
    acquired = cm.acquire_checkpoint("ckpt_remote_only_1")
    assert acquired == fake_dl

    # 3. Storage inspection & safe recovery of disposable audit workspace
    audit_ws = cfg.workspaces_dir / "audit_Disposable"
    audit_ws.mkdir(parents=True)
    (audit_ws / "temp.bin").write_bytes(b"0" * 4096)

    sm = StorageManager(cfg, store)
    rep = sm.inspect_storage()
    assert rep["categories_bytes"]["temporary_clones_and_workspaces"] >= 4096
    rec = sm.recover_storage(dry_run=False)
    assert rec["total_bytes_freed"] >= 4096
    assert not audit_ws.exists()
    assert (cfg.reports_dir / "DELETION_RECEIPTS.jsonl").exists()


def test_hysteresis_and_deferral_to_eligible_experiment(tmp_nexus: tuple[NexusConfig, NexusStore]) -> None:
    cfg, store = tmp_nexus
    # Set minimum_free_disk_gb to just below actual free disk so normal fits but +0.2 extra defers
    mon = ResourceMonitor(cfg)
    free_gib = mon.snapshot().disk_free_gb
    cfg.resource_profile.minimum_free_disk_gb = free_gib - 0.1
    cfg.resource_profile.resume_hysteresis_gib = 0.5

    # Resuming must fail hysteresis check
    ok_res, _ = mon.check_preflight(resuming=True)
    assert ok_res is False

    # Oversized experiment (original_repo_python est 0.2 GiB) is deferred while lightweight baseline runs
    from nexus_research.schemas import ExperimentManifest

    sched = CampaignScheduler(cfg, store)
    big = ExperimentManifest(
        experiment_id="exp_big_defer",
        project_id="github:kai9987kai/Supermix",
        programme=Programme.SUPERMIX,
        repository_url="https://github.com/kai9987kai/Supermix",
        architecture_identity="Supermix",
        training_config={"adapter": "original_repo_python", "repository_url": "https://github.com/kai9987kai/Supermix", "entrypoint": "main.py"},
    )
    small = ExperimentManifest(
        experiment_id="exp_small_ok",
        project_id="github:kai9987kai/SONAPSE-central",
        programme=Programme.SONAPSE,
        repository_url="https://github.com/kai9987kai/SONAPSE-central",
        architecture_identity="sonapse_connectome_plasticity",
        training_config={"adapter": "sonapse_connectome_plasticity", "seed": 7, "steps": 5},
    )
    store.upsert_experiment(big)
    store.upsert_experiment(small)
    done = sched.start()
    assert any(e.experiment_id == "exp_small_ok" and e.status.value == "completed" for e in done)
    assert store.get_experiment("exp_big_defer").status.value == "deferred"


def test_playwright_html_lab_execution(tmp_nexus: tuple[NexusConfig, NexusStore], tmp_path: Path) -> None:
    from nexus_research.browser_adapter import PlaywrightHTMLAdapter

    cfg, _ = tmp_nexus
    lab_dir = tmp_path / "html_lab"
    lab_dir.mkdir()
    (lab_dir / "index.html").write_text(
        """<!DOCTYPE html><html><body><canvas id="c"></canvas>
        <script>
          let s = 0;
          window.initialise = (cfg) => { s = cfg.seed || 1; };
          window.step = (n) => { s += n; };
          window.getMetrics = () => ({ fitness: 0.91, steps_run: s });
          window.exportCheckpoint = () => ({ state: s });
        </script></body></html>""",
        encoding="utf-8",
    )
    adapter = PlaywrightHTMLAdapter(cfg)
    res = adapter.run({"local_dir": str(lab_dir), "entrypoint": "index.html", "seed": 5}, tmp_path / "ws")
    assert res.success is True
    assert res.metrics["has_research_bridge"] == 1.0
    assert res.metrics["fitness"] == 0.91
    assert res.metrics["console_errors"] == 0.0
    assert res.checkpoint_path is not None

