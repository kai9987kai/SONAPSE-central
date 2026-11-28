"""Operational SQLite storage, DuckDB analytical queries, and Parquet export."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from nexus_research.config import NexusConfig
from nexus_research.schemas import (
    SCHEMA_VERSION,
    ArtifactRecord,
    CheckpointManifest,
    ExperimentManifest,
    FailureRecord,
    HuggingFaceArtifact,
    HypothesisRecord,
    MechanismRecord,
    PaperRecord,
    ProjectRecord,
    ProjectRelationship,
)
from nexus_research.security import sha256_json


class NexusStore:
    """Unified operational and analytical store for NEXUS."""

    def __init__(self, config: NexusConfig) -> None:
        self.config = config
        self.config.ensure_dirs()
        self.db_path = config.db_path
        self._init_db()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS schema_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    programme TEXT NOT NULL,
                    disposition TEXT NOT NULL,
                    head_sha TEXT,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS project_relationships (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_project_id TEXT NOT NULL,
                    target_project_id TEXT NOT NULL,
                    relationship_type TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    UNIQUE(source_project_id, target_project_id, relationship_type)
                );
                CREATE TABLE IF NOT EXISTS hf_artifacts (
                    repo_id TEXT PRIMARY KEY,
                    repo_type TEXT NOT NULL,
                    programme TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS experiments (
                    experiment_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    programme TEXT NOT NULL,
                    status TEXT NOT NULL,
                    evidence_quality TEXT NOT NULL,
                    dedup_hash TEXT,
                    integrity_hash TEXT,
                    payload TEXT NOT NULL,
                    start_timestamp TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS learning_curves (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    experiment_id TEXT NOT NULL,
                    step INTEGER NOT NULL,
                    metric_name TEXT NOT NULL,
                    metric_value REAL NOT NULL,
                    recorded_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS checkpoints (
                    checkpoint_id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    programme TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    retention_tag TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS mechanisms (
                    mechanism_id TEXT PRIMARY KEY,
                    programme TEXT NOT NULL,
                    name TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS failures (
                    failure_id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    failure_type TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS hypotheses (
                    hypothesis_id TEXT PRIMARY KEY,
                    programme TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS papers (
                    paper_id TEXT PRIMARY KEY,
                    programme TEXT NOT NULL,
                    epistemic_status TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS campaigns (
                    campaign_id TEXT PRIMARY KEY,
                    programme TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS artifacts (
                    artifact_id TEXT PRIMARY KEY,
                    sha256 TEXT NOT NULL,
                    storage_tier TEXT NOT NULL,
                    local_available INTEGER NOT NULL,
                    last_accessed TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                """
            )
            conn.execute(
                "INSERT OR REPLACE INTO schema_meta(key, value) VALUES('schema_version', ?)",
                (SCHEMA_VERSION,),
            )

    # --- Projects ---
    def upsert_project(self, record: ProjectRecord) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO projects(project_id, name, programme, disposition, head_sha, payload, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.project_id,
                    record.name,
                    record.programme.value,
                    record.disposition.value,
                    record.head_sha,
                    record.model_dump_json(),
                    record.updated_at,
                ),
            )

    def list_projects(self, programme: Optional[str] = None) -> List[ProjectRecord]:
        with self.connect() as conn:
            if programme and programme != "all":
                rows = conn.execute("SELECT payload FROM projects WHERE programme = ? ORDER BY name", (programme,)).fetchall()
            else:
                rows = conn.execute("SELECT payload FROM projects ORDER BY name").fetchall()
        return [ProjectRecord.model_validate_json(r["payload"]) for r in rows]

    def get_project(self, project_id: str) -> Optional[ProjectRecord]:
        with self.connect() as conn:
            row = conn.execute("SELECT payload FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        return ProjectRecord.model_validate_json(row["payload"]) if row else None

    def upsert_relationship(self, rel: ProjectRelationship) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO project_relationships(source_project_id, target_project_id, relationship_type, payload)
                VALUES (?, ?, ?, ?)
                """,
                (rel.source_project_id, rel.target_project_id, rel.relationship_type, rel.model_dump_json()),
            )

    def list_relationships(self) -> List[ProjectRelationship]:
        with self.connect() as conn:
            rows = conn.execute("SELECT payload FROM project_relationships").fetchall()
        return [ProjectRelationship.model_validate_json(r["payload"]) for r in rows]

    # --- Hugging Face Artifacts ---
    def upsert_hf_artifact(self, art: HuggingFaceArtifact) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO hf_artifacts(repo_id, repo_type, programme, payload) VALUES (?, ?, ?, ?)",
                (art.repo_id, art.repo_type, art.programme.value, art.model_dump_json()),
            )

    def list_hf_artifacts(self) -> List[HuggingFaceArtifact]:
        with self.connect() as conn:
            rows = conn.execute("SELECT payload FROM hf_artifacts ORDER BY repo_id").fetchall()
        return [HuggingFaceArtifact.model_validate_json(r["payload"]) for r in rows]

    # --- Experiments & Deduplication ---
    @staticmethod
    def compute_dedup_hash(exp: ExperimentManifest) -> str:
        return sha256_json(
            {
                "project_id": exp.project_id,
                "git_revision": exp.git_revision,
                "protocol": exp.protocol,
                "training_config": exp.training_config,
                "random_seed": exp.random_seed,
                "evaluation_metrics": exp.evaluation_metrics,
                "raw_artifact_refs": sorted(exp.raw_artifact_refs),
            }
        )

    def find_duplicate_experiment(self, exp: ExperimentManifest) -> Optional[str]:
        dhash = self.compute_dedup_hash(exp)
        with self.connect() as conn:
            row = conn.execute("SELECT experiment_id FROM experiments WHERE dedup_hash = ?", (dhash,)).fetchone()
        return str(row["experiment_id"]) if row else None

    def upsert_experiment(self, exp: ExperimentManifest) -> None:
        dhash = self.compute_dedup_hash(exp)
        exp.integrity_hash = sha256_json(exp.model_dump(mode="json", exclude={"integrity_hash"}))
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO experiments(
                    experiment_id, project_id, programme, status, evidence_quality,
                    dedup_hash, integrity_hash, payload, start_timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exp.experiment_id,
                    exp.project_id,
                    exp.programme.value,
                    exp.status.value,
                    exp.evidence_quality.value,
                    dhash,
                    exp.integrity_hash,
                    exp.model_dump_json(),
                    exp.start_timestamp,
                ),
            )

    def get_experiment(self, experiment_id: str) -> Optional[ExperimentManifest]:
        with self.connect() as conn:
            row = conn.execute("SELECT payload FROM experiments WHERE experiment_id = ?", (experiment_id,)).fetchone()
        return ExperimentManifest.model_validate_json(row["payload"]) if row else None

    def list_experiments(
        self, programme: Optional[str] = None, status: Optional[str] = None
    ) -> List[ExperimentManifest]:
        query = "SELECT payload FROM experiments WHERE 1=1"
        params: List[Any] = []
        if programme and programme != "all":
            query += " AND programme = ?"
            params.append(programme)
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY start_timestamp DESC"
        with self.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [ExperimentManifest.model_validate_json(r["payload"]) for r in rows]

    def record_learning_point(
        self, experiment_id: str, step: int, metric_name: str, metric_value: float, recorded_at: str
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO learning_curves(experiment_id, step, metric_name, metric_value, recorded_at) VALUES (?, ?, ?, ?, ?)",
                (experiment_id, step, metric_name, metric_value, recorded_at),
            )

    def get_learning_curve(self, experiment_id: str) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT step, metric_name, metric_value, recorded_at FROM learning_curves WHERE experiment_id = ? ORDER BY step",
                (experiment_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    # --- Checkpoints ---
    def upsert_checkpoint(self, ckpt: CheckpointManifest) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO checkpoints(
                    checkpoint_id, experiment_id, project_id, programme, sha256, retention_tag, payload
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ckpt.checkpoint_id,
                    ckpt.experiment_id,
                    ckpt.project_id,
                    ckpt.programme.value,
                    ckpt.sha256,
                    ckpt.retention_tag,
                    ckpt.model_dump_json(),
                ),
            )

    def list_checkpoints(self, programme: Optional[str] = None) -> List[CheckpointManifest]:
        with self.connect() as conn:
            if programme and programme != "all":
                rows = conn.execute("SELECT payload FROM checkpoints WHERE programme = ?", (programme,)).fetchall()
            else:
                rows = conn.execute("SELECT payload FROM checkpoints").fetchall()
        return [CheckpointManifest.model_validate_json(r["payload"]) for r in rows]

    # --- Mechanisms, Failures, Hypotheses, Papers, Campaigns ---
    def upsert_mechanism(self, mech: MechanismRecord) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO mechanisms(mechanism_id, programme, name, payload) VALUES (?, ?, ?, ?)",
                (mech.mechanism_id, mech.programme.value, mech.name, mech.model_dump_json()),
            )

    def list_mechanisms(self, programme: Optional[str] = None) -> List[MechanismRecord]:
        with self.connect() as conn:
            if programme and programme != "all":
                rows = conn.execute("SELECT payload FROM mechanisms WHERE programme = ?", (programme,)).fetchall()
            else:
                rows = conn.execute("SELECT payload FROM mechanisms").fetchall()
        return [MechanismRecord.model_validate_json(r["payload"]) for r in rows]

    def upsert_failure(self, fail: FailureRecord) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO failures(failure_id, experiment_id, project_id, failure_type, payload) VALUES (?, ?, ?, ?, ?)",
                (fail.failure_id, fail.experiment_id, fail.project_id, fail.failure_type, fail.model_dump_json()),
            )

    def list_failures(self) -> List[FailureRecord]:
        with self.connect() as conn:
            rows = conn.execute("SELECT payload FROM failures").fetchall()
        return [FailureRecord.model_validate_json(r["payload"]) for r in rows]

    def upsert_hypothesis(self, hyp: HypothesisRecord) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO hypotheses(hypothesis_id, programme, status, payload) VALUES (?, ?, ?, ?)",
                (hyp.hypothesis_id, hyp.programme.value, hyp.status, hyp.model_dump_json()),
            )

    def list_hypotheses(self, programme: Optional[str] = None) -> List[HypothesisRecord]:
        with self.connect() as conn:
            if programme and programme != "all":
                rows = conn.execute("SELECT payload FROM hypotheses WHERE programme = ?", (programme,)).fetchall()
            else:
                rows = conn.execute("SELECT payload FROM hypotheses").fetchall()
        return [HypothesisRecord.model_validate_json(r["payload"]) for r in rows]

    def upsert_paper(self, paper: PaperRecord) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO papers(paper_id, programme, epistemic_status, payload) VALUES (?, ?, ?, ?)",
                (paper.paper_id, paper.programme.value, paper.epistemic_status, paper.model_dump_json()),
            )

    def list_papers(self, programme: Optional[str] = None) -> List[PaperRecord]:
        with self.connect() as conn:
            if programme and programme != "all":
                rows = conn.execute("SELECT payload FROM papers WHERE programme = ?", (programme,)).fetchall()
            else:
                rows = conn.execute("SELECT payload FROM papers").fetchall()
        return [PaperRecord.model_validate_json(r["payload"]) for r in rows]

    def upsert_campaign(self, campaign_id: str, programme: str, status: str, payload: Dict[str, Any], created_at: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO campaigns(campaign_id, programme, status, payload, created_at) VALUES (?, ?, ?, ?, ?)",
                (campaign_id, programme, status, json.dumps(payload), created_at),
            )

    def list_campaigns(self) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT payload FROM campaigns ORDER BY created_at DESC").fetchall()
        return [json.loads(r["payload"]) for r in rows]

    # --- Universal Artifact Registry ---
    def upsert_artifact(self, art: ArtifactRecord) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO artifacts(
                    artifact_id, sha256, storage_tier, local_available, last_accessed, payload
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    art.artifact_id,
                    art.sha256,
                    art.storage_tier.value,
                    1 if art.local_available else 0,
                    art.last_accessed,
                    art.model_dump_json(),
                ),
            )

    def list_artifacts(self, tier: Optional[str] = None) -> List[ArtifactRecord]:
        with self.connect() as conn:
            if tier:
                rows = conn.execute("SELECT payload FROM artifacts WHERE storage_tier = ? ORDER BY last_accessed", (tier,)).fetchall()
            else:
                rows = conn.execute("SELECT payload FROM artifacts ORDER BY last_accessed").fetchall()
        return [ArtifactRecord.model_validate_json(r["payload"]) for r in rows]

    # --- Parquet & DuckDB ---
    def export_projects_parquet(self, path: Optional[Path] = None) -> Path:
        target = path or (self.config.registry_dir / "projects.parquet")
        target.parent.mkdir(parents=True, exist_ok=True)
        projects = self.list_projects()
        rows = [
            {
                "project_id": p.project_id,
                "name": p.name,
                "owner": p.owner,
                "canonical_url": p.canonical_url,
                "programme": p.programme.value,
                "disposition": p.disposition.value,
                "is_seed": p.is_seed,
                "is_archived": p.is_archived,
                "is_fork": p.is_fork,
                "head_sha": p.head_sha or "",
                "primary_language": p.primary_language or "",
                "trainable": p.trainable,
                "discovered_at": p.discovered_at,
            }
            for p in projects
        ]
        table = pa.Table.from_pylist(rows) if rows else pa.table({"project_id": pa.array([], type=pa.string())})
        pq.write_table(table, target)
        return target

    def query_duckdb(self, sql: str) -> List[Dict[str, Any]]:
        """Run an analytical DuckDB query over exported Parquet or attached SQLite."""
        con = duckdb.connect(database=":memory:")
        try:
            con.execute(f"ATTACH '{self.db_path.as_posix()}' AS nexus_sqlite (TYPE SQLITE, READ_ONLY);")
            rel = con.execute(sql)
            cols = [d[0] for d in rel.description]
            return [dict(zip(cols, row)) for row in rel.fetchall()]
        finally:
            con.close()
