"""Hugging Face Hub provisioning, card generation, publication controls, and sync."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from huggingface_hub import HfApi

from nexus_research.config import HF_PROVISION_REPOS, NexusConfig
from nexus_research.schemas import SCHEMA_VERSION, utc_now_iso
from nexus_research.security import SecurityError, scan_path_for_secrets


class HuggingFaceManager:
    """Idempotent provisioning and evidence synchronisation with Hugging Face Hub."""

    def __init__(self, config: NexusConfig, api: Optional[HfApi] = None) -> None:
        self.config = config
        self.api = api or HfApi()

    def verify_identity(self) -> str:
        try:
            info = self.api.whoami()
        except Exception as exc:
            raise RuntimeError(
                "Hugging Face authentication missing or invalid. "
                "Run `hf auth login` or set the `HF_TOKEN` environment variable."
            ) from exc
        name = str(info.get("name", ""))
        if not name:
            raise RuntimeError("Could not determine authenticated Hugging Face username.")
        return name

    def _build_card_content(self, spec: Dict[str, str]) -> str:
        repo_id = spec["repo_id"]
        repo_type = spec["repo_type"]
        programme = spec["programme"]
        purpose = spec["purpose"]
        if repo_type == "space":
            return (
                f"---\n"
                f"title: {repo_id.split('/')[-1]}\n"
                f"emoji: 🔬\n"
                f"colorFrom: indigo\n"
                f"colorTo: slate\n"
                f"sdk: static\n"
                f"pinned: false\n"
                f"---\n\n"
                f"# {repo_id}\n\n"
                f"**Programme:** `{programme}`  \n"
                f"**Purpose:** {purpose}\n\n"
                f"Part of the SONAPSE-CENTRAL & SUPERMIX-CENTRAL unified NEXUS scientific evidence infrastructure.\n"
            )
        if repo_type == "model":
            return (
                f"---\n"
                f"tags:\n"
                f"- nexus-research\n"
                f"- {programme}\n"
                f"library_name: nexus-research\n"
                f"---\n\n"
                f"# {repo_id}\n\n"
                f"**Programme:** `{programme}`  \n"
                f"**Purpose:** {purpose}\n\n"
                f"Managed by `nexus_research` v{SCHEMA_VERSION}. Checkpoints are content-addressed and SHA-256 verified.\n"
            )
        return (
            f"---\n"
            f"tags:\n"
            f"- nexus-research\n"
            f"- {programme}\n"
            f"- scientific-evidence\n"
            f"---\n\n"
            f"# {repo_id}\n\n"
            f"**Programme:** `{programme}`  \n"
            f"**Purpose:** {purpose}\n\n"
            f"Schema version: `{SCHEMA_VERSION}`  \n"
            f"Managed by `nexus_research`. Historical evidence is append-only and never silently overwritten.\n"
        )

    @staticmethod
    def _build_space_html(spec: Dict[str, str]) -> str:
        name = spec["repo_id"].split("/")[-1]
        purpose = spec["purpose"]
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>{name} — NEXUS Observatory</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 2rem; }}
    .card {{ max-width: 820px; margin: 0 auto; background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 2rem; }}
    h1 {{ margin-top: 0; color: #38bdf8; }}
    code {{ background: #0f172a; padding: 0.2rem 0.4rem; border-radius: 4px; }}
  </style>
</head>
<body>
  <div class="card">
    <h1>{name}</h1>
    <p>{purpose}</p>
    <p>Run the local observatory with <code>nexus dashboard</code> or sync evidence with <code>nexus sync --huggingface</code>.</p>
  </div>
</body>
</html>
"""

    def provision_repositories(
        self,
        dry_run: bool = False,
        private: Optional[bool] = None,
    ) -> List[Dict[str, Any]]:
        is_private = self.config.default_private_hf if private is None else private
        if not is_private and not self.config.resource_profile.allow_publication_without_review:
            raise RuntimeError(
                "Refusing public provisioning: `allow_publication_without_review` is False in resource profile."
            )

        user = self.verify_identity()
        results: List[Dict[str, Any]] = []

        for spec in HF_PROVISION_REPOS:
            repo_id = spec["repo_id"]
            repo_type = spec["repo_type"]
            status = "dry_run"

            if not dry_run:
                create_kwargs: Dict[str, Any] = {
                    "repo_id": repo_id,
                    "repo_type": repo_type,
                    "private": is_private,
                    "exist_ok": True,
                }
                if repo_type == "space":
                    create_kwargs["space_sdk"] = "static"
                self.api.create_repo(**create_kwargs)

                # Bootstrap README.md and schema only if missing (never overwrite historical evidence)
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = Path(tmp)
                    if not self.api.file_exists(repo_id=repo_id, filename="README.md", repo_type=repo_type):
                        readme = tmp_path / "README.md"
                        readme.write_text(self._build_card_content(spec), encoding="utf-8")
                        self.api.upload_file(
                            path_or_fileobj=str(readme),
                            path_in_repo="README.md",
                            repo_id=repo_id,
                            repo_type=repo_type,
                            commit_message="Initialize NEXUS repository card",
                        )

                    if not self.api.file_exists(repo_id=repo_id, filename="nexus_schema.json", repo_type=repo_type):
                        schema_file = tmp_path / "nexus_schema.json"
                        schema_file.write_text(
                            json.dumps(
                                {
                                    "schema_version": SCHEMA_VERSION,
                                    "repo_id": repo_id,
                                    "programme": spec["programme"],
                                    "provisioned_by": user,
                                    "provisioned_at": utc_now_iso(),
                                },
                                indent=2,
                            ),
                            encoding="utf-8",
                        )
                        self.api.upload_file(
                            path_or_fileobj=str(schema_file),
                            path_in_repo="nexus_schema.json",
                            repo_id=repo_id,
                            repo_type=repo_type,
                            commit_message="Initialize NEXUS schema metadata",
                        )

                    if repo_type == "space" and not self.api.file_exists(
                        repo_id=repo_id, filename="index.html", repo_type="space"
                    ):
                        html = tmp_path / "index.html"
                        html.write_text(self._build_space_html(spec), encoding="utf-8")
                        self.api.upload_file(
                            path_or_fileobj=str(html),
                            path_in_repo="index.html",
                            repo_id=repo_id,
                            repo_type="space",
                            commit_message="Initialize static Observatory Space",
                        )
                status = "provisioned"

            results.append(
                {
                    "repo_id": repo_id,
                    "repo_type": repo_type,
                    "private": is_private,
                    "owner_verified": user,
                    "status": status,
                }
            )
        return results

    def _safe_upload_dir(self, local_dir: Path, repo_id: str, repo_type: str, path_in_repo: str, dry_run: bool) -> Dict[str, Any]:
        if not local_dir.exists():
            return {"repo_id": repo_id, "uploaded_files": 0, "status": "skipped_missing"}
        # Campaign III: fresh repository working copies (*_repo/) and run workspaces (*_state/, *_work/) are scratch
        # copies of code and model files already preserved elsewhere; never re-upload them (a 599 MB checkpoint did).
        skip = ["*_repo/**", "*_state/**", "*_work/**", "**/__pycache__/**"]
        files = [p for p in local_dir.rglob("*") if p.is_file() and not any(
            part.endswith(("_repo", "_state", "_work")) or part == "__pycache__" for part in p.relative_to(local_dir).parts[:-1])]
        for f in files:
            hits = scan_path_for_secrets(f)
            if hits:
                raise SecurityError(f"Secret pattern detected in {f}; aborting upload to {repo_id}.")
        if dry_run:
            return {"repo_id": repo_id, "uploaded_files": len(files), "status": "dry_run"}
        self.api.upload_folder(
            folder_path=str(local_dir),
            path_in_repo=path_in_repo,
            repo_id=repo_id,
            repo_type=repo_type,
            ignore_patterns=skip,
            commit_message=f"NEXUS evidence sync ({utc_now_iso()})",
        )
        return {"repo_id": repo_id, "uploaded_files": len(files), "status": "synced"}

    def sync_evidence(self, dry_run: bool = False) -> List[Dict[str, Any]]:
        self.verify_identity()
        outcomes: List[Dict[str, Any]] = []
        outcomes.append(
            self._safe_upload_dir(
                self.config.registry_dir,
                f"{self.config.hf_owner}/NEXUS-REGISTRY",
                "dataset",
                "registry",
                dry_run,
            )
        )
        outcomes.append(
            self._safe_upload_dir(
                self.config.reports_dir,
                f"{self.config.hf_owner}/NEXUS-RESEARCH-PAPERS",
                "dataset",
                "reports",
                dry_run,
            )
        )
        outcomes.append(
            self._safe_upload_dir(
                self.config.evidence_dir / "sonapse",
                f"{self.config.hf_owner}/SONAPSE-EVIDENCE",
                "dataset",
                "evidence",
                dry_run,
            )
        )
        outcomes.append(
            self._safe_upload_dir(
                self.config.evidence_dir / "supermix",
                f"{self.config.hf_owner}/SUPERMIX-EVIDENCE",
                "dataset",
                "evidence",
                dry_run,
            )
        )
        return outcomes

    def set_publication_visibility(self, repo_id: str, repo_type: str, private: bool, reviewed: bool = False) -> Dict[str, Any]:
        if not private and not reviewed and not self.config.resource_profile.allow_publication_without_review:
            raise RuntimeError("Cannot make repository public without explicit review confirmation (`reviewed=True`).")
        self.verify_identity()
        self.api.update_repo_visibility(repo_id=repo_id, private=private, repo_type=repo_type)
        return {"repo_id": repo_id, "repo_type": repo_type, "private": private}
