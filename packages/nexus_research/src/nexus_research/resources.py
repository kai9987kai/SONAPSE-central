"""Resource monitoring, disk quota enforcement, and pause/resume controls."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import psutil

from nexus_research.config import NexusConfig


@dataclass
class ResourceSnapshot:
    cpu_percent: float
    ram_total_gb: float
    ram_available_gb: float
    disk_free_gb: float
    workspace_used_gb: float
    thermal_celsius: Optional[float]
    pause_requested: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cpu_percent": round(self.cpu_percent, 2),
            "ram_total_gb": round(self.ram_total_gb, 2),
            "ram_available_gb": round(self.ram_available_gb, 2),
            "disk_free_gb": round(self.disk_free_gb, 2),
            "workspace_used_gb": round(self.workspace_used_gb, 4),
            "thermal_celsius": self.thermal_celsius,
            "pause_requested": self.pause_requested,
        }


def dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    total = 0
    for p in path.rglob("*"):
        if p.is_file():
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return total


class ResourceMonitor:
    def __init__(self, config: NexusConfig) -> None:
        self.config = config

    def snapshot(self) -> ResourceSnapshot:
        vm = psutil.virtual_memory()
        usage = shutil.disk_usage(self.config.root_dir)
        ws_bytes = dir_size_bytes(self.config.workspaces_dir)
        temp: Optional[float] = None
        try:
            temps = psutil.sensors_temperatures()  # type: ignore[attr-defined]
            if temps:
                first_group = next(iter(temps.values()))
                if first_group:
                    temp = float(first_group[0].current)
        except Exception:
            temp = None

        return ResourceSnapshot(
            cpu_percent=psutil.cpu_percent(interval=0.1),
            ram_total_gb=vm.total / (1024**3),
            ram_available_gb=vm.available / (1024**3),
            disk_free_gb=usage.free / (1024**3),
            workspace_used_gb=ws_bytes / (1024**3),
            thermal_celsius=temp,
            pause_requested=self.is_pause_requested(),
        )

    def check_preflight(self, required_extra_gib: float = 0.0, resuming: bool = False) -> tuple[bool, str]:
        snap = self.snapshot()
        prof = self.config.resource_profile
        if snap.pause_requested and not resuming:
            return False, "Pause requested via PAUSE_REQUESTED flag."
        min_gib = prof.minimum_free_disk_gb + (prof.resume_hysteresis_gib if resuming else 0.0) + required_extra_gib
        if snap.disk_free_gb < min_gib:
            return (
                False,
                f"Insufficient free disk: {snap.disk_free_gb:.2f} GiB < required {min_gib:.2f} GiB.",
            )
        if snap.workspace_used_gb > prof.workspace_limit_gb:
            return (
                False,
                f"Workspace quota exceeded: {snap.workspace_used_gb:.2f} GiB > limit {prof.workspace_limit_gb:.2f} GiB.",
            )
        return True, "OK"

    def is_pause_requested(self) -> bool:
        return self.config.pause_flag_path.exists()

    def request_pause(self) -> Path:
        self.config.ensure_dirs()
        self.config.pause_flag_path.write_text("pause requested\n", encoding="utf-8")
        return self.config.pause_flag_path

    def clear_pause(self) -> bool:
        if self.config.pause_flag_path.exists():
            self.config.pause_flag_path.unlink()
            return True
        return False

    def safe_cleanup_workspace(self, workspace_path: Path, archived_verified: bool) -> tuple[bool, str]:
        """Delete a disposable workspace only if safety & archive policies pass."""
        prof = self.config.resource_profile
        if not workspace_path.exists():
            return True, "Workspace already absent."
        if prof.verified_archive_before_cleanup and not archived_verified:
            return False, "Refusing cleanup: results have not been verified as archived."
        if not prof.delete_unarchived_results and not archived_verified:
            return False, "Refusing cleanup: delete_unarchived_results is False."

        git_dir = workspace_path / ".git"
        if git_dir.exists() and not prof.delete_uncommitted_files:
            res = subprocess.run(
                ["git", "-C", str(workspace_path), "status", "--porcelain"],
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode == 0 and res.stdout.strip():
                return False, "Refusing cleanup: workspace has uncommitted git changes."

        import os
        import stat

        def _handle_readonly(func: Any, path_str: str, exc: BaseException) -> None:
            os.chmod(path_str, stat.S_IWRITE)
            func(path_str)

        shutil.rmtree(workspace_path, onexc=_handle_readonly)
        return True, "Workspace cleaned."
