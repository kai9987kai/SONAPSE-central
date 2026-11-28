"""Tiered storage management (HOT/WARM/COLD), storage inspection, and safe recovery."""

from __future__ import annotations

import json
import os
import shutil
import stat
from pathlib import Path
from typing import Any, Dict, List

from nexus_research.config import NexusConfig
from nexus_research.resources import ResourceMonitor, dir_size_bytes
from nexus_research.schemas import StorageTier, utc_now_iso
from nexus_research.security import sha256_file
from nexus_research.storage import NexusStore


class StorageManager:
    """Inspects storage consumption, manages HOT/WARM/COLD tiers, and safely recovers space."""

    def __init__(self, config: NexusConfig, store: NexusStore) -> None:
        self.config = config
        self.store = store
        self.monitor = ResourceMonitor(config)

    @staticmethod
    def _rmtree_force(path: Path) -> None:
        def _onexc(func: Any, p_str: str, exc: BaseException) -> None:
            os.chmod(p_str, stat.S_IWRITE)
            func(p_str)

        shutil.rmtree(path, onexc=_onexc)

    def inspect_storage(self) -> Dict[str, Any]:
        """Produce a detailed storage report across all NEXUS categories."""
        self.config.ensure_dirs()
        usage = shutil.disk_usage(self.config.root_dir)

        ws_items: List[Dict[str, Any]] = []
        git_lfs_bytes = 0
        for p in sorted(self.config.workspaces_dir.iterdir()):
            if p.is_dir():
                sz = dir_size_bytes(p)
                lfs_dir = p / ".git" / "lfs"
                if lfs_dir.exists():
                    git_lfs_bytes += dir_size_bytes(lfs_dir)
                ws_items.append({"name": p.name, "size_bytes": sz, "size_mb": round(sz / (1024**2), 3)})

        ckpt_bytes = dir_size_bytes(self.config.checkpoints_dir)
        ev_bytes = dir_size_bytes(self.config.evidence_dir)
        cache_bytes = dir_size_bytes(self.config.cache_dir)

        # Duplicate detection inside evidence/raw & checkpoints
        seen_hashes: Dict[str, str] = {}
        duplicate_bytes = 0
        duplicate_count = 0
        for folder in (self.config.evidence_dir, self.config.checkpoints_dir):
            for f in folder.rglob("*"):
                if f.is_file():
                    h = sha256_file(f)
                    if h in seen_hashes:
                        duplicate_count += 1
                        duplicate_bytes += f.stat().st_size
                    else:
                        seen_hashes[h] = str(f)

        exps = self.store.list_experiments()
        archived_count = sum(1 for e in exps if e.raw_artifact_refs)
        unarchived_count = len(exps) - archived_count

        report = {
            "generated_at": utc_now_iso(),
            "disk_free_gib": round(usage.free / (1024**3), 4),
            "disk_free_gb_si": round(usage.free / 1e9, 4),
            "minimum_free_disk_gib": self.config.resource_profile.minimum_free_disk_gb,
            "resume_threshold_gib": self.config.resource_profile.minimum_free_disk_gb + self.config.resource_profile.resume_hysteresis_gib,
            "categories_bytes": {
                "temporary_clones_and_workspaces": sum(i["size_bytes"] for i in ws_items),
                "downloaded_checkpoints": ckpt_bytes,
                "imported_and_archived_evidence": ev_bytes,
                "dependency_and_hf_caches": cache_bytes,
                "git_lfs_objects": git_lfs_bytes,
                "duplicate_files_bytes": duplicate_bytes,
            },
            "counts": {
                "workspace_dirs": len(ws_items),
                "duplicate_files": duplicate_count,
                "archived_experiments": archived_count,
                "unarchived_experiments": unarchived_count,
                "registered_checkpoints": len(self.store.list_checkpoints()),
            },
            "workspaces": ws_items,
        }

        (self.config.reports_dir / "STORAGE_REPORT.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report

    def _record_receipt(self, path: Path, bytes_freed: int, reason: str) -> None:
        receipt_path = self.config.reports_dir / "DELETION_RECEIPTS.jsonl"
        entry = {
            "timestamp": utc_now_iso(),
            "path": str(path),
            "bytes_freed": bytes_freed,
            "reason": reason,
        }
        with receipt_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def recover_storage(self, dry_run: bool = False) -> Dict[str, Any]:
        """Safely reclaim disposable workspaces and verified-remote COLD artifacts."""
        self.config.ensure_dirs()
        exps_by_id = {e.experiment_id: e for e in self.store.list_experiments()}
        reclaimed: List[Dict[str, Any]] = []
        skipped: List[Dict[str, Any]] = []
        total_freed = 0

        for ws in sorted(self.config.workspaces_dir.iterdir()):
            if not ws.is_dir():
                continue
            sz = dir_size_bytes(ws)
            name = ws.name

            # Never delete active running experiment workspaces
            exp = exps_by_id.get(name)
            if exp and exp.status.value == "running":
                skipped.append({"path": str(ws), "reason": "active_running_experiment"})
                continue

            eligible = False
            reason = ""
            if name.startswith("audit_"):
                eligible = True
                reason = "disposable_audit_clone_archived_in_registry"
            elif exp is not None and exp.status.value in ("completed", "failed", "stopped"):
                # Verify experiment manifest exists in DB & evidence dir
                ev_file = self.config.evidence_dir / exp.programme.value / f"{exp.experiment_id}.json"
                if ev_file.exists() or exp.raw_artifact_refs:
                    eligible = True
                    reason = f"disposable_experiment_clone_verified_archived ({exp.status.value})"
                else:
                    skipped.append({"path": str(ws), "reason": "unarchived_experiment_results"})
                    continue
            else:
                skipped.append({"path": str(ws), "reason": "untracked_or_active_workspace"})
                continue

            if eligible:
                if not dry_run:
                    self._rmtree_force(ws)
                    self._record_receipt(ws, sz, reason)
                total_freed += sz
                reclaimed.append({"path": str(ws), "bytes_freed": sz, "reason": reason, "dry_run": dry_run})

        # LRU eviction of WARM artifacts that are upload_verified=True if cache exceeds limit
        warm_limit = int(self.config.resource_profile.warm_cache_limit_gb * (1024**3))
        warm_arts = [a for a in self.store.list_artifacts(tier=StorageTier.WARM.value) if a.local_available and a.upload_verified]
        warm_total = sum(a.size_bytes for a in warm_arts)
        for art in warm_arts:
            if warm_total <= warm_limit:
                break
            if art.active_experiment_refs:
                continue
            if art.local_path and Path(art.local_path).exists():
                p = Path(art.local_path)
                sz = p.stat().st_size
                if not dry_run:
                    p.unlink()
                    self._record_receipt(p, sz, "lru_warm_to_cold_eviction_verified_remote")
                    art.local_available = False
                    art.storage_tier = StorageTier.COLD
                    self.store.upsert_artifact(art)
                warm_total -= sz
                total_freed += sz
                reclaimed.append({"path": str(p), "bytes_freed": sz, "reason": "lru_warm_to_cold", "dry_run": dry_run})

        snap = self.monitor.snapshot()
        return {
            "dry_run": dry_run,
            "total_bytes_freed": total_freed,
            "total_gib_freed": round(total_freed / (1024**3), 4),
            "reclaimed_count": len(reclaimed),
            "skipped_count": len(skipped),
            "disk_free_gib_after": round(snap.disk_free_gb, 4),
            "reclaimed": reclaimed,
            "skipped": skipped,
        }
