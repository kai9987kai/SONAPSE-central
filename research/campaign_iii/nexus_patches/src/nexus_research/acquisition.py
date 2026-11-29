"""Size-aware, partial, and sparse Git repository acquisition."""

from __future__ import annotations

import os
import stat
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

from nexus_research.config import NexusConfig
from nexus_research.resources import ResourceMonitor


class RepoAcquisitionManager:
    """Acquires repositories selectively using blobless/sparse clones and LFS skipping."""

    def __init__(self, config: NexusConfig) -> None:
        self.config = config
        self.monitor = ResourceMonitor(config)

    @staticmethod
    def _cleanup(path: Path) -> None:
        if path.exists():
            shutil.rmtree(path, onexc=lambda f, p, e: (os.chmod(p, stat.S_IWRITE), f(p)))

    def estimate_repo_metadata(self, repo_url: str) -> Dict[str, Any]:
        """Query GitHub API for repository size (KB) and default branch without cloning."""
        if "github.com/" not in repo_url:
            return {"estimated_gib": 0.05, "default_branch": "main"}
        parts = repo_url.rstrip("/").split("github.com/")[-1].split("/")
        if len(parts) < 2:
            return {"estimated_gib": 0.05, "default_branch": "main"}
        owner, repo = parts[0], parts[1].removesuffix(".git")
        headers = {"Accept": "application/vnd.github+json"}
        try:
            tok = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=False)
            if tok.returncode == 0 and tok.stdout.strip():
                headers["Authorization"] = f"Bearer {tok.stdout.strip()}"
        except OSError:
            pass
        try:
            r = requests.get(f"https://api.github.com/repos/{owner}/{repo}", headers=headers, timeout=10)
            if r.status_code == 200:
                d = r.json()
                size_kb = int(d.get("size", 1024))
                return {
                    "estimated_gib": round((size_kb * 1024) / (1024**3), 4),
                    "size_kb": size_kb,
                    "default_branch": d.get("default_branch", "main"),
                }
        except Exception:
            pass
        return {"estimated_gib": 0.05, "default_branch": "main"}

    def acquire_selective(
        self,
        repo_url: str,
        dest: Path,
        sparse_paths: Optional[List[str]] = None,
        timeout_sec: int = 120,
        max_retries: int = 2,
    ) -> Tuple[Optional[str], str]:
        """Clone selectively using blobless shallow clone + LFS skip + optional sparse checkout."""
        meta = self.estimate_repo_metadata(repo_url)
        # With --filter=blob:none + sparse checkout, only source blobs are fetched (bounded estimate)
        est_req = min(0.5, float(meta.get("estimated_gib", 0.05)))
        ok, msg = self.monitor.check_preflight(required_extra_gib=est_req)
        if not ok:
            return None, f"Preflight blocked acquisition: {msg}"

        env = os.environ.copy()
        env["GIT_LFS_SKIP_SMUDGE"] = "1"
        env["GIT_TERMINAL_PROMPT"] = "0"

        last_err = ""
        # Transient network failures (DNS, connection resets) get long backoff -- a short
        # outage previously failed four queued jobs within seconds. Wait ~7.5 min in total.
        network_waits = [int(x) for x in os.environ.get("NEXUS_NETWORK_WAITS", "30,60,120,240").split(",") if x.strip()]
        transient = ("could not resolve host", "unable to access", "timed out", "connection reset",
                     "failed to connect", "early eof", "rpc failed", "remote end hung up")
        attempt = 0
        while True:
            self._cleanup(dest)
            cmd = [
                "git",
                "-c", "filter.lfs.smudge=",
                "-c", "filter.lfs.required=false",
                "clone",
                "--depth", "1",
                "--filter=blob:none",
                "--no-checkout",
                "--single-branch",
                repo_url,
                str(dest),
            ]
            try:
                res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout_sec, check=False)
                if res.returncode != 0:
                    last_err = (res.stderr.strip() or "git clone failed")[:200]
                    if any(t in last_err.lower() for t in transient) and network_waits:
                        time.sleep(network_waits.pop(0))
                        continue
                    if attempt < max_retries:
                        time.sleep(2**attempt)
                        attempt += 1
                        continue
                    return None, last_err

                if sparse_paths:
                    subprocess.run(
                        ["git", "-C", str(dest), "sparse-checkout", "init", "--no-cone"],
                        env=env, capture_output=True, text=True, check=False,
                    )
                    subprocess.run(
                        ["git", "-C", str(dest), "sparse-checkout", "set", *sparse_paths],
                        env=env, capture_output=True, text=True, check=False,
                    )
                else:
                    # Exclude huge binary/model extensions during checkout by default
                    subprocess.run(
                        ["git", "-C", str(dest), "sparse-checkout", "init", "--no-cone"],
                        env=env, capture_output=True, text=True, check=False,
                    )
                    subprocess.run(
                        [
                            "git", "-C", str(dest), "sparse-checkout", "set",
                            "/*", "!*.pt", "!*.pth", "!*.safetensors", "!*.bin", "!*.onnx", "!*.gguf", "!*.zip", "!*.tar.gz",
                        ],
                        env=env, capture_output=True, text=True, check=False,
                    )

                co = subprocess.run(
                    ["git", "-C", str(dest), "checkout"],
                    env=env, capture_output=True, text=True, timeout=timeout_sec, check=False,
                )
                if co.returncode != 0:
                    # Fallback: normal checkout if sparse pattern matched nothing
                    subprocess.run(["git", "-C", str(dest), "sparse-checkout", "disable"], env=env, capture_output=True, check=False)
                    subprocess.run(["git", "-C", str(dest), "checkout"], env=env, capture_output=True, timeout=timeout_sec, check=False)

                sha_res = subprocess.run(["git", "-C", str(dest), "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
                if sha_res.returncode != 0:
                    return None, "empty repository (no HEAD commit)"
                return sha_res.stdout.strip(), "ok"
            except subprocess.TimeoutExpired:
                last_err = f"selective clone timed out after {timeout_sec}s"
                self._cleanup(dest)
                if attempt < max_retries:
                    time.sleep(2**attempt)
                    attempt += 1
                    continue
                return None, last_err
