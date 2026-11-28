"""Security, integrity hashing, secret scanning, and safe I/O helpers."""

from __future__ import annotations

import hashlib
import json
import re
import tarfile
import zipfile
from pathlib import Path
from typing import Any, List

SECRET_PATTERNS = [
    re.compile(r"\bhf_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgh[opsu]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
]


class SecurityError(RuntimeError):
    """Raised when a security or integrity check fails."""


def safe_resolve(base_dir: Path, target: Path | str) -> Path:
    """Resolve target within base_dir, raising SecurityError on path traversal."""
    base = base_dir.resolve()
    resolved = (base / target).resolve()
    if resolved != base and base not in resolved.parents:
        raise SecurityError(f"Path traversal detected: {target} escapes {base}")
    return resolved


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_json(obj: Any) -> str:
    canonical = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def scan_text_for_secrets(text: str) -> List[str]:
    findings: List[str] = []
    for pat in SECRET_PATTERNS:
        if pat.search(text):
            findings.append(pat.pattern)
    return findings


def scan_path_for_secrets(path: Path, max_bytes: int = 2_000_000) -> List[str]:
    if not path.is_file() or path.stat().st_size > max_bytes:
        return []
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    return scan_text_for_secrets(text)


def safe_extract_zip(zip_path: Path, dest_dir: Path) -> List[Path]:
    extracted: List[Path] = []
    dest_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            target = safe_resolve(dest_dir, member.filename)
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(member, "r") as src, target.open("wb") as dst:
                    dst.write(src.read())
                extracted.append(target)
    return extracted


def safe_extract_tar(tar_path: Path, dest_dir: Path) -> List[Path]:
    extracted: List[Path] = []
    dest_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "r:*") as tf:
        for member in tf.getmembers():
            if member.issym() or member.islnk():
                raise SecurityError(f"Refusing symlink in archive: {member.name}")
            target = safe_resolve(dest_dir, member.name)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                src = tf.extractfile(member)
                if src is not None:
                    with src, target.open("wb") as dst:
                        dst.write(src.read())
                    extracted.append(target)
    return extracted


def safe_load_torch(path: Path) -> Any:
    """Load PyTorch tensors safely without executing arbitrary pickle code."""
    import torch

    return torch.load(path, map_location="cpu", weights_only=True)
