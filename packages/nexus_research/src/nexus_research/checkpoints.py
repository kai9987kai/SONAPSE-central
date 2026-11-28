"""Unified, content-addressed, lazy-acquirable checkpoint management."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from huggingface_hub import hf_hub_download

from nexus_research.config import NexusConfig
from nexus_research.resources import ResourceMonitor
from nexus_research.schemas import ArtifactRecord, CheckpointManifest, Programme, StorageTier
from nexus_research.security import safe_load_torch, sha256_file
from nexus_research.storage import NexusStore


class CheckpointManager:
    """Manages local & remote-reference checkpoints with SHA-256 verification and lazy acquisition."""

    def __init__(self, config: NexusConfig, store: NexusStore) -> None:
        self.config = config
        self.store = store
        self.monitor = ResourceMonitor(config)

    def register_checkpoint(
        self,
        source_file: Path,
        experiment_id: str,
        project_id: str,
        programme: Programme,
        fmt: str,
        retention_tag: str = "latest",
        step: int = 0,
        metric_name: Optional[str] = None,
        metric_value: Optional[float] = None,
    ) -> CheckpointManifest:
        if not source_file.exists():
            raise FileNotFoundError(f"Checkpoint not found: {source_file}")

        digest = sha256_file(source_file)
        dest_dir = self.config.checkpoints_dir / programme.value / digest[:2]
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_file = dest_dir / f"{digest[:16]}_{source_file.name}"
        if not dest_file.exists():
            shutil.copy2(source_file, dest_file)

        size_b = dest_file.stat().st_size
        ckpt = CheckpointManifest(
            checkpoint_id=f"ckpt_{digest[:12]}_{retention_tag}",
            experiment_id=experiment_id,
            project_id=project_id,
            programme=programme,
            file_path=str(dest_file),
            format=fmt,
            sha256=digest,
            size_bytes=size_b,
            retention_tag=retention_tag,
            step=step,
            metric_name=metric_name,
            metric_value=metric_value,
            verified=True,
            local_available=True,
        )
        self.store.upsert_checkpoint(ckpt)
        self.store.upsert_artifact(
            ArtifactRecord(
                artifact_id=ckpt.checkpoint_id,
                sha256=digest,
                original_source=project_id,
                size_bytes=size_b,
                storage_tier=StorageTier.HOT if retention_tag in ("latest", "best") else StorageTier.WARM,
                local_path=str(dest_file),
                local_available=True,
                active_experiment_refs=[experiment_id],
            )
        )
        return ckpt

    def register_remote_reference(
        self,
        checkpoint_id: str,
        experiment_id: str,
        project_id: str,
        programme: Programme,
        fmt: str,
        sha256: str,
        size_bytes: int,
        hf_repo_id: str,
        remote_path: str,
        remote_revision: str = "main",
        retention_tag: str = "historical",
    ) -> CheckpointManifest:
        """Register a checkpoint as a remote reference without downloading its binary content."""
        ckpt = CheckpointManifest(
            checkpoint_id=checkpoint_id,
            experiment_id=experiment_id,
            project_id=project_id,
            programme=programme,
            file_path=None,
            format=fmt,
            sha256=sha256,
            size_bytes=size_bytes,
            retention_tag=retention_tag,
            verified=True,
            local_available=False,
            uploaded_to_hf=True,
            hf_repo_id=hf_repo_id,
            remote_path=remote_path,
            remote_revision=remote_revision,
        )
        self.store.upsert_checkpoint(ckpt)
        self.store.upsert_artifact(
            ArtifactRecord(
                artifact_id=checkpoint_id,
                sha256=sha256,
                original_source=project_id,
                size_bytes=size_bytes,
                storage_tier=StorageTier.COLD,
                local_path=None,
                remote_repo_id=hf_repo_id,
                remote_path=remote_path,
                remote_revision=remote_revision,
                local_available=False,
                upload_verified=True,
            )
        )
        return ckpt

    def acquire_checkpoint(self, checkpoint_id: str) -> Path:
        """Lazily acquire a checkpoint locally if it is currently COLD/remote-only."""
        ckpts = {c.checkpoint_id: c for c in self.store.list_checkpoints()}
        ckpt = ckpts.get(checkpoint_id)
        if not ckpt:
            raise KeyError(f"Checkpoint not found: {checkpoint_id}")
        if ckpt.local_available and ckpt.file_path and Path(ckpt.file_path).exists():
            return Path(ckpt.file_path)

        req_gib = ckpt.size_bytes / (1024**3)
        ok, msg = self.monitor.check_preflight(required_extra_gib=req_gib)
        if not ok:
            raise RuntimeError(f"Cannot acquire checkpoint {checkpoint_id}: {msg}")
        if not ckpt.hf_repo_id or not ckpt.remote_path:
            raise RuntimeError(f"Checkpoint {checkpoint_id} has no remote source for lazy acquisition.")

        downloaded = Path(
            hf_hub_download(
                repo_id=ckpt.hf_repo_id,
                filename=ckpt.remote_path,
                revision=ckpt.remote_revision or "main",
                repo_type="model",
                local_dir=str(self.config.cache_dir / "hf_models" / ckpt.hf_repo_id.replace("/", "_")),
            )
        )
        ckpt.file_path = str(downloaded)
        ckpt.local_available = True
        self.store.upsert_checkpoint(ckpt)
        return downloaded

    def verify_all(self) -> Dict[str, Any]:
        ckpts = self.store.list_checkpoints()
        passed_local = 0
        remote_refs = 0
        failed: List[str] = []
        for c in ckpts:
            if not c.local_available or not c.file_path:
                if c.hf_repo_id and c.remote_path:
                    remote_refs += 1
                else:
                    failed.append(c.checkpoint_id)
                continue
            p = Path(c.file_path)
            if not p.exists() or sha256_file(p) != c.sha256:
                failed.append(c.checkpoint_id)
            else:
                passed_local += 1
        return {
            "total": len(ckpts),
            "verified": passed_local + remote_refs,
            "local_verified": passed_local,
            "remote_references": remote_refs,
            "failed": failed,
        }

    def load_safe(self, ckpt: CheckpointManifest) -> Any:
        p = self.acquire_checkpoint(ckpt.checkpoint_id)
        if sha256_file(p) != ckpt.sha256:
            raise RuntimeError(f"SHA-256 mismatch for checkpoint {ckpt.checkpoint_id}")
        if ckpt.format == "torch_weights_only":
            return safe_load_torch(p)
        if ckpt.format == "npz":
            import numpy as np

            return np.load(p, allow_pickle=False)
        if ckpt.format in ("json", "scx"):
            import json

            return json.loads(p.read_text(encoding="utf-8"))
        raise ValueError(f"Unsupported safe load format: {ckpt.format}")
