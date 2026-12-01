"""Persistent, restart-recoverable background scientific worker for NEXUS."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, Optional

from nexus_research.config import NexusConfig
from nexus_research.hf_sync import HuggingFaceManager
from nexus_research.resources import ResourceMonitor
from nexus_research.scheduler import CampaignScheduler
from nexus_research.schemas import ExperimentStatus, utc_now_iso
from nexus_research.storage import NexusStore

_ES_CONTINUOUS, _ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001


def _hold_awake(on: bool) -> None:
    """Ask Windows not to idle-sleep while a job runs (no settings change; released after).
    A no-op on other platforms or if the call is unavailable. Lid close / manual sleep still sleep."""
    if os.name != "nt":
        return
    try:
        import ctypes
        flags = _ES_CONTINUOUS | (_ES_SYSTEM_REQUIRED if on else 0)
        ctypes.windll.kernel32.SetThreadExecutionState(flags)
    except Exception:
        pass


class PersistentResearchWorker:
    """Runs eligible queued experiments continuously within daily compute and disk budgets."""

    def __init__(self, config: Optional[NexusConfig] = None) -> None:
        self.config = config or NexusConfig.load()
        self.config.ensure_dirs()
        self.store = NexusStore(self.config)
        self.scheduler = CampaignScheduler(self.config, self.store)
        self.monitor = ResourceMonitor(self.config)
        self.heartbeat_path = self.config.data_dir / "worker_heartbeat.json"
        self.stop_flag_path = self.config.data_dir / "STOP_WORKER"

    def _write_heartbeat(
        self,
        state: str,
        started_at: str,
        session_completed: int,
        daily_compute_sec: float,
        active_exp: Optional[str] = None,
        note: str = "",
    ) -> None:
        snap = self.monitor.snapshot()
        queued_n = len(self.store.list_experiments(status=ExperimentStatus.QUEUED.value))
        deferred_n = len(self.store.list_experiments(status=ExperimentStatus.DEFERRED.value))
        payload: Dict[str, Any] = {
            "pid": os.getpid(),
            "state": state,
            "started_at": started_at,
            "last_heartbeat": utc_now_iso(),
            "active_experiment_id": active_exp,
            "queued_remaining": queued_n,
            "deferred_remaining": deferred_n,
            "session_completed": session_completed,
            "daily_compute_seconds_used": round(daily_compute_sec, 2),
            "max_daily_compute_hours": self.config.resource_profile.max_daily_compute_hours,
            "disk_free_gib": round(snap.disk_free_gb, 4),
            "cpu_percent": round(snap.cpu_percent, 2),
            "pause_requested": snap.pause_requested,
            "note": note,
        }
        self.heartbeat_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @property
    def _daily_ledger(self) -> Path:
        return Path(self.config.root_dir) / "data" / "daily_compute.json"

    def _daily_used(self) -> float:
        try:
            return float(json.loads(self._daily_ledger.read_text()).get(time.strftime("%Y-%m-%d"), 0.0))
        except (OSError, ValueError):
            return 0.0

    def _add_daily(self, seconds: float) -> float:
        try:
            data = json.loads(self._daily_ledger.read_text())
        except (OSError, ValueError):
            data = {}
        today = time.strftime("%Y-%m-%d")
        data[today] = float(data.get(today, 0.0)) + float(seconds)
        self._daily_ledger.write_text(json.dumps(data, indent=1))
        return data[today]

    def request_stop(self) -> Path:
        self.stop_flag_path.write_text("stop requested\n", encoding="utf-8")
        return self.stop_flag_path

    def status(self) -> Dict[str, Any]:
        if not self.heartbeat_path.exists():
            return {"running": False, "reason": "No worker_heartbeat.json found."}
        data = json.loads(self.heartbeat_path.read_text(encoding="utf-8"))
        pid = int(data.get("pid", -1))
        alive = False
        if pid > 0:
            try:
                import psutil

                alive = psutil.pid_exists(pid)
            except Exception:
                alive = False
        data["process_alive"] = alive
        return data

    def run_forever(self, poll_seconds: int = 15, max_iterations: Optional[int] = None) -> None:
        if self.stop_flag_path.exists():
            self.stop_flag_path.unlink()

        # Restart recovery: reset any stale RUNNING experiments from an interrupted worker back to QUEUED
        for stale in self.store.list_experiments(status=ExperimentStatus.RUNNING.value):
            stale.status = ExperimentStatus.QUEUED
            self.store.upsert_experiment(stale)

        started_at = utc_now_iso()
        session_completed = 0
        daily_compute_sec = self._daily_used()
        max_daily_sec = self.config.resource_profile.max_daily_compute_hours * 3600.0
        iters = 0

        self._write_heartbeat("idle_starting", started_at, session_completed, daily_compute_sec)

        while True:
            iters += 1
            if self.stop_flag_path.exists():
                self._write_heartbeat("stopped", started_at, session_completed, daily_compute_sec, note="STOP_WORKER flag detected.")
                break

            daily_compute_sec = self._daily_used()  # per-date ledger: survives restarts, resets at local midnight
            if daily_compute_sec >= max_daily_sec:
                self._write_heartbeat("daily_budget_reached", started_at, session_completed, daily_compute_sec, note="Daily compute budget reached; sleeping.")
                if max_iterations and iters >= max_iterations:
                    break
                time.sleep(poll_seconds)
                continue

            if self.monitor.is_pause_requested():
                self._write_heartbeat("paused", started_at, session_completed, daily_compute_sec, note="Paused via PAUSE_REQUESTED.")
                if max_iterations and iters >= max_iterations:
                    break
                time.sleep(poll_seconds)
                continue

            queued = self.store.list_experiments(status=ExperimentStatus.QUEUED.value)
            if not queued:
                self._write_heartbeat("waiting_for_queue", started_at, session_completed, daily_compute_sec, note="Queue empty; awaiting new experiments.")
                if max_iterations and iters >= max_iterations:
                    break
                time.sleep(poll_seconds)
                continue

            next_exp = queued[-1]
            self._write_heartbeat("running_experiment", started_at, session_completed, daily_compute_sec, active_exp=next_exp.experiment_id)
            t0 = time.perf_counter()
            # Independent heartbeat: the scheduler runs the job synchronously, so without this thread the heartbeat
            # froze for the whole job (seen during the 2026-12-01 ANTIPODE run). Records child PIDs, runtime and the
            # newest file write under the job's workspace as a scientific-progress timestamp. It never kills anything.
            import threading
            hb_stop = threading.Event()
            base_daily = daily_compute_sec

            def _job_heartbeat(exp_id: str = next_exp.experiment_id) -> None:
                ws = Path(self.config.root_dir) / "data" / "workspaces" / exp_id
                while not hb_stop.wait(30):
                    try:
                        import psutil
                        kids = [c.pid for c in psutil.Process(os.getpid()).children(recursive=True)]
                    except Exception:
                        kids = []
                    newest = None
                    try:
                        if ws.exists():
                            m = max((p.stat().st_mtime for p in ws.rglob("*") if p.is_file() and ".git" not in p.parts), default=None)
                            newest = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(m)) if m else None
                    except OSError:
                        pass
                    runtime = time.perf_counter() - t0
                    self._write_heartbeat("running_experiment", started_at, session_completed, base_daily + runtime, active_exp=exp_id,
                                          note=json.dumps({"child_pids": kids, "runtime_seconds": round(runtime, 1),
                                                           "last_progress_write": newest, "workspace": str(ws)}))
            hb = threading.Thread(target=_job_heartbeat, daemon=True); hb.start()
            # Hold a system-required power request for the duration of the job: idle sleep
            # (Modern Standby) previously froze runs mid-experiment and inflated wall-clock timeouts.
            _hold_awake(True)
            try:
                done_list = self.scheduler.start(max_experiments=1)
            finally:
                _hold_awake(False)
                hb_stop.set()
            elapsed = time.perf_counter() - t0
            daily_compute_sec = self._add_daily(elapsed)

            if done_list:
                session_completed += len(done_list)
                if self.config.resource_profile.auto_upload and session_completed % 3 == 0:
                    try:
                        HuggingFaceManager(self.config).sync_evidence(dry_run=False)
                    except Exception:
                        pass

            self._write_heartbeat("idle_between_runs", started_at, session_completed, daily_compute_sec)
            if max_iterations and iters >= max_iterations:
                break
            time.sleep(2)
