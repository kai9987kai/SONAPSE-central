"""Exhaustive GitHub & Hugging Face repository discovery and classification."""

from __future__ import annotations

import csv
import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from huggingface_hub import HfApi

from nexus_research.config import (
    DISCOVERY_KEYWORDS,
    SONAPSE_SEED_REPOS,
    SUPERMIX_MODEL_FAMILIES,
    SUPERMIX_SEED_REPOS,
    NexusConfig,
)
from nexus_research.schemas import (
    HuggingFaceArtifact,
    Programme,
    ProjectRecord,
    ProjectRelationship,
    RepoDisposition,
    utc_now_iso,
)
from nexus_research.storage import NexusStore


def _build_seed_lookup() -> Dict[str, Tuple[Programme, str]]:
    lookup: Dict[str, Tuple[Programme, str]] = {}
    sonapse_names = set()
    for cat, names in SONAPSE_SEED_REPOS.items():
        for n in names:
            sonapse_names.add(n.lower())
            lookup[n.lower()] = (Programme.SONAPSE, cat)
    for cat, names in SUPERMIX_SEED_REPOS.items():
        for n in names:
            if n.lower() in sonapse_names:
                lookup[n.lower()] = (Programme.SHARED, f"shared:{cat}")
            else:
                lookup[n.lower()] = (Programme.SUPERMIX, cat)
    lookup["sonapse-central"] = (Programme.SONAPSE, "central_programme")
    lookup["supermix-central"] = (Programme.SUPERMIX, "central_programme")
    return lookup


SEED_LOOKUP = _build_seed_lookup()


class DiscoveryEngine:
    """Enumerates GitHub and Hugging Face ecosystems with pagination and produces coverage reports."""

    def __init__(self, config: NexusConfig, store: NexusStore) -> None:
        self.config = config
        self.store = store

    def _fetch_github_repos_rest(self, owner: str) -> List[Dict[str, Any]]:
        """Paginate GitHub REST API using Link headers (and gh token if available)."""
        headers = {"Accept": "application/vnd.github+json"}
        try:
            tok = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=False)
            if tok.returncode == 0 and tok.stdout.strip():
                headers["Authorization"] = f"Bearer {tok.stdout.strip()}"
        except OSError:
            pass

        repos: List[Dict[str, Any]] = []
        # If authenticated as owner, /user/repos?affiliation=owner includes private repos too
        url: Optional[str] = f"https://api.github.com/users/{owner}/repos?per_page=100&type=owner&sort=updated"
        if "Authorization" in headers:
            # Verify if authenticated user matches owner
            me = requests.get("https://api.github.com/user", headers=headers, timeout=15)
            if me.status_code == 200 and me.json().get("login", "").lower() == owner.lower():
                url = "https://api.github.com/user/repos?per_page=100&affiliation=owner&sort=updated"

        while url:
            resp = requests.get(url, headers=headers, timeout=20)
            resp.raise_for_status()
            batch = resp.json()
            if not isinstance(batch, list):
                break
            repos.extend(batch)
            url = resp.links.get("next", {}).get("url")
        return repos

    def classify_github_repo(self, raw: Dict[str, Any]) -> ProjectRecord:
        name = str(raw["name"])
        owner = str(raw.get("owner", {}).get("login", self.config.github_owner))
        desc = raw.get("description") or ""
        topics = list(raw.get("topics") or [])
        text_blob = f"{name} {desc} {' '.join(topics)}".lower()

        matched_kw = [kw for kw in DISCOVERY_KEYWORDS if kw in text_blob]
        matched_families = [fam for fam in SUPERMIX_MODEL_FAMILIES if fam.lower() in text_blob]

        seed_info = SEED_LOOKUP.get(name.lower())
        is_seed = seed_info is not None
        seed_cat = seed_info[1] if seed_info else None

        if seed_info:
            programme = seed_info[0]
        elif "sonapse" in text_blob or "connectome" in text_blob or "neuron" in text_blob:
            programme = Programme.SONAPSE
        elif "supermix" in text_blob or "archimedes" in text_blob or "poseidon" in text_blob:
            programme = Programme.SUPERMIX
        elif matched_kw:
            programme = Programme.SHARED
        else:
            programme = Programme.UNRELATED

        if raw.get("archived"):
            disposition = RepoDisposition.DUPLICATE_OR_HISTORICAL if not is_seed else RepoDisposition.CORE_RESEARCH
        elif is_seed and seed_cat in ("core_sonapse", "core_supermix", "central_programme"):
            disposition = RepoDisposition.CORE_RESEARCH
        elif programme == Programme.SHARED and is_seed:
            disposition = RepoDisposition.SHARED_RESEARCH
        elif any(w in text_blob for w in ("atlas", "observatory", "studio", "playground", "visual")):
            disposition = RepoDisposition.VISUALISATION_TOOL
        elif any(w in text_blob for w in ("faultline", "crosswire", "causal", "counterform", "causeway", "tessera")):
            disposition = RepoDisposition.ANALYSIS_INSTRUMENT
        elif any(w in text_blob for w in ("sim", "simulator", "simulation", "biolab", "mvm")):
            disposition = RepoDisposition.DETERMINISTIC_SIMULATION
        elif is_seed:
            disposition = RepoDisposition.RELATED_RESEARCH
        elif matched_kw:
            disposition = RepoDisposition.PENDING_INSPECTION
        else:
            disposition = RepoDisposition.UNRELATED

        trainable = any(
            w in text_blob for w in ("train", "supermix", "evo", "lab", "tether", "aether", "expanse", "neural", "cifar")
        ) and disposition not in (RepoDisposition.UNRELATED, RepoDisposition.DESIGN_ONLY_PROJECT)

        evidence_parts = []
        if is_seed:
            evidence_parts.append(f"seed_category={seed_cat}")
        if matched_kw:
            evidence_parts.append(f"keywords={','.join(matched_kw[:8])}")
        if raw.get("archived"):
            evidence_parts.append("archived=true")
        if raw.get("fork"):
            evidence_parts.append("fork=true")

        return ProjectRecord(
            project_id=f"github:{owner}/{name}",
            name=name,
            owner=owner,
            canonical_url=str(raw.get("html_url", f"https://github.com/{owner}/{name}")),
            source="github",
            programme=programme,
            disposition=disposition,
            seed_category=seed_cat,
            is_seed=is_seed,
            is_archived=bool(raw.get("archived", False)),
            is_fork=bool(raw.get("fork", False)),
            is_private=bool(raw.get("private", False)),
            default_branch=str(raw.get("default_branch", "main")),
            head_sha=None,
            primary_language=raw.get("language"),
            description=desc or None,
            topics=topics,
            matched_keywords=matched_kw,
            model_families=matched_families,
            classification_evidence="; ".join(evidence_parts) or "metadata_only",
            trainable=trainable,
        )

    def discover_github(self, owner: Optional[str] = None) -> List[ProjectRecord]:
        target_owner = owner or self.config.github_owner
        raw_repos = self._fetch_github_repos_rest(target_owner)
        seen_lower = set()
        records: List[ProjectRecord] = []

        for raw in raw_repos:
            rec = self.classify_github_repo(raw)
            seen_lower.add(rec.name.lower())
            self.store.upsert_project(rec)
            records.append(rec)

        # Ensure every seed repository is accounted for even if inaccessible or missing
        for seed_name_lower, (prog, cat) in SEED_LOOKUP.items():
            if seed_name_lower not in seen_lower:
                rec = ProjectRecord(
                    project_id=f"github:{target_owner}/{seed_name_lower}",
                    name=seed_name_lower,
                    owner=target_owner,
                    canonical_url=f"https://github.com/{target_owner}/{seed_name_lower}",
                    source="github",
                    programme=prog,
                    disposition=RepoDisposition.INACCESSIBLE,
                    seed_category=cat,
                    is_seed=True,
                    classification_evidence="Not returned by GitHub API (inaccessible, renamed, or deleted).",
                )
                self.store.upsert_project(rec)
                records.append(rec)

        self._build_relationships(records)
        self._write_registry_outputs(records)
        return records

    def _build_relationships(self, records: List[ProjectRecord]) -> None:
        by_name = {r.name.lower(): r for r in records}
        for r in records:
            if r.programme == Programme.SHARED:
                for central in ("sonapse-central", "supermix-central"):
                    if central in by_name:
                        self.store.upsert_relationship(
                            ProjectRelationship(
                                source_project_id=r.project_id,
                                target_project_id=by_name[central].project_id,
                                relationship_type="cross_programme",
                                evidence=f"Shared research project ({r.seed_category or 'keyword'})",
                            )
                        )
            elif r.programme == Programme.SONAPSE and "sonapse-central" in by_name and r.name.lower() != "sonapse-central":
                self.store.upsert_relationship(
                    ProjectRelationship(
                        source_project_id=r.project_id,
                        target_project_id=by_name["sonapse-central"].project_id,
                        relationship_type="member_of_programme",
                        evidence=r.classification_evidence,
                    )
                )
            elif r.programme == Programme.SUPERMIX and "supermix-central" in by_name and r.name.lower() != "supermix-central":
                self.store.upsert_relationship(
                    ProjectRelationship(
                        source_project_id=r.project_id,
                        target_project_id=by_name["supermix-central"].project_id,
                        relationship_type="member_of_programme",
                        evidence=r.classification_evidence,
                    )
                )

    def discover_huggingface(self, owner: Optional[str] = None) -> List[HuggingFaceArtifact]:
        target_owner = owner or self.config.hf_owner
        api = HfApi()
        artifacts: List[HuggingFaceArtifact] = []

        for repo_type, fetcher in (
            ("model", lambda: api.list_models(author=target_owner)),
            ("dataset", lambda: api.list_datasets(author=target_owner)),
            ("space", lambda: api.list_spaces(author=target_owner)),
        ):
            try:
                items = list(fetcher())
            except Exception:
                items = []
            for item in items:
                rid = str(item.id)
                low = rid.lower()
                if "sonapse" in low or "connectome" in low or "neuro" in low:
                    prog = Programme.SONAPSE
                elif "supermix" in low:
                    prog = Programme.SUPERMIX
                elif "nexus" in low or "omnis" in low:
                    prog = Programme.CROSS_RESEARCH
                else:
                    prog = Programme.SHARED

                art = HuggingFaceArtifact(
                    repo_id=rid,
                    repo_type=repo_type,
                    owner=target_owner,
                    private=bool(getattr(item, "private", False)),
                    tags=list(getattr(item, "tags", None) or []),
                    sha=getattr(item, "sha", None),
                    downloads=int(getattr(item, "downloads", 0) or 0),
                    likes=int(getattr(item, "likes", 0) or 0),
                    programme=prog,
                    disposition=RepoDisposition.CORE_RESEARCH if "nexus" in low or "sonapse" in low or "supermix" in low else RepoDisposition.RELATED_RESEARCH,
                )
                self.store.upsert_hf_artifact(art)
                artifacts.append(art)

        self.config.registry_dir.mkdir(parents=True, exist_ok=True)
        (self.config.registry_dir / "huggingface_inventory.json").write_text(
            json.dumps([a.model_dump(mode="json") for a in artifacts], indent=2),
            encoding="utf-8",
        )
        return artifacts

    def _write_registry_outputs(self, records: List[ProjectRecord]) -> None:
        self.config.ensure_dirs()
        reg = self.config.registry_dir
        rep = self.config.reports_dir

        (reg / "projects.json").write_text(
            json.dumps([r.model_dump(mode="json") for r in records], indent=2),
            encoding="utf-8",
        )
        self.store.export_projects_parquet(reg / "projects.parquet")

        rels = self.store.list_relationships()
        (reg / "project_relationships.json").write_text(
            json.dumps([rel.model_dump(mode="json") for rel in rels], indent=2),
            encoding="utf-8",
        )

        pending = [r.model_dump(mode="json") for r in records if r.disposition == RepoDisposition.PENDING_INSPECTION]
        (reg / "pending_repositories.json").write_text(json.dumps(pending, indent=2), encoding="utf-8")

        with (reg / "repository_coverage.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["project_id", "name", "programme", "disposition", "is_seed", "is_archived", "is_fork", "trainable", "canonical_url"])
            for r in records:
                writer.writerow([
                    r.project_id, r.name, r.programme.value, r.disposition.value,
                    r.is_seed, r.is_archived, r.is_fork, r.trainable, r.canonical_url,
                ])

        # Generate REPOSITORY_AUDIT.md
        by_prog: Dict[str, int] = {}
        by_disp: Dict[str, int] = {}
        for r in records:
            by_prog[r.programme.value] = by_prog.get(r.programme.value, 0) + 1
            by_disp[r.disposition.value] = by_disp.get(r.disposition.value, 0) + 1

        lines = [
            "# NEXUS Repository Discovery & Coverage Report",
            "",
            f"Generated at: `{utc_now_iso()}`  ",
            f"Total repositories catalogued: **{len(records)}**",
            "",
            "## Breakdown by Programme",
            "",
            "| Programme | Count |",
            "|---|---|",
        ]
        for k, v in sorted(by_prog.items()):
            lines.append(f"| `{k}` | {v} |")
        lines.extend(["", "## Breakdown by Disposition", "", "| Disposition | Count |", "|---|---|"])
        for k, v in sorted(by_disp.items()):
            lines.append(f"| `{k}` | {v} |")
        lines.extend(["", "## Pending Inspection Queue", ""])
        if pending:
            for p in pending:
                lines.append(f"- [{p['name']}]({p['canonical_url']}) — {p['classification_evidence']}")
        else:
            lines.append("- None.")
        (rep / "REPOSITORY_AUDIT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
