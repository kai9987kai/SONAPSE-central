"""Versioned Pydantic schemas for NEXUS scientific evidence and registries."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

SCHEMA_VERSION = "1.0.0"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Programme(str, Enum):
    SONAPSE = "sonapse"
    SUPERMIX = "supermix"
    SHARED = "shared"
    CROSS_RESEARCH = "cross_research"
    OMNIS_PRIME = "omnis_prime"
    UNRELATED = "unrelated"


class RepoDisposition(str, Enum):
    CORE_RESEARCH = "core_research"
    RELATED_RESEARCH = "related_research"
    SHARED_RESEARCH = "shared_research"
    TRAINABLE_EXPERIMENT = "trainable_experiment"
    DETERMINISTIC_SIMULATION = "deterministic_simulation"
    ANALYSIS_INSTRUMENT = "analysis_instrument"
    VISUALISATION_TOOL = "visualisation_tool"
    DATA_SOURCE = "data_source"
    DESIGN_ONLY_PROJECT = "design_only_project"
    DUPLICATE_OR_HISTORICAL = "duplicate_or_historical_version"
    EXTERNAL_DEPENDENCY = "external_dependency"
    UNRELATED = "unrelated"
    INACCESSIBLE = "inaccessible"
    PENDING_INSPECTION = "pending_inspection"


class EvidenceQuality(str, Enum):
    UNVERIFIED_HISTORICAL_CLAIM = "unverified_historical_claim"
    RAW_EXPERIMENTAL_ARTIFACT = "raw_experimental_artifact"
    RECONSTRUCTED_RESULT = "reconstructed_result"
    REPRODUCIBLE_EXPERIMENT = "reproducible_experiment"
    CONTROLLED_EXPERIMENT = "controlled_experiment"
    REPLICATED_FINDING = "replicated_finding"
    NEGATIVE_RESULT = "negative_result"
    INCONCLUSIVE_RESULT = "inconclusive_result"
    EXTERNAL_SCIENTIFIC_EVIDENCE = "external_scientific_evidence"


class RuntimeTier(str, Enum):
    SMOKE = "smoke"
    PILOT = "pilot"
    EXTENDED = "extended"
    LONGITUDINAL = "longitudinal"
    DEEP_LONGITUDINAL = "deep_longitudinal"
    MULTI_GENERATION = "multi_generation"


class ExperimentStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    DEFERRED = "deferred"
    COMPLETED = "completed"
    FAILED = "failed"
    STOPPED = "stopped"
    RESUMED = "resumed"


class StorageTier(str, Enum):
    HOT = "hot"
    WARM = "warm"
    COLD = "cold"


class ArtifactRecord(BaseModel):
    schema_version: str = SCHEMA_VERSION
    artifact_id: str
    sha256: str
    original_source: str
    repository_revision: Optional[str] = None
    size_bytes: int = 0
    storage_tier: StorageTier = StorageTier.WARM
    local_path: Optional[str] = None
    remote_repo_id: Optional[str] = None
    remote_path: Optional[str] = None
    remote_revision: Optional[str] = None
    local_available: bool = False
    last_accessed: str = Field(default_factory=utc_now_iso)
    active_experiment_refs: List[str] = Field(default_factory=list)
    upload_verified: bool = False
    retention_priority: int = 50
    created_at: str = Field(default_factory=utc_now_iso)


class ProjectRecord(BaseModel):
    schema_version: str = SCHEMA_VERSION
    project_id: str
    name: str
    owner: str
    canonical_url: str
    source: str = "github"
    programme: Programme = Programme.SHARED
    disposition: RepoDisposition = RepoDisposition.PENDING_INSPECTION
    seed_category: Optional[str] = None
    is_seed: bool = False
    is_archived: bool = False
    is_fork: bool = False
    is_private: bool = False
    default_branch: str = "main"
    head_sha: Optional[str] = None
    primary_language: Optional[str] = None
    description: Optional[str] = None
    topics: List[str] = Field(default_factory=list)
    matched_keywords: List[str] = Field(default_factory=list)
    embedded_modules: List[str] = Field(default_factory=list)
    model_families: List[str] = Field(default_factory=list)
    classification_evidence: str = ""
    adapter_name: Optional[str] = None
    trainable: bool = False
    discovered_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class ProjectRelationship(BaseModel):
    schema_version: str = SCHEMA_VERSION
    source_project_id: str
    target_project_id: str
    relationship_type: str  # e.g., shares_mechanism, fork_of, embeds_module, depends_on, cross_programme
    evidence: str = ""
    discovered_at: str = Field(default_factory=utc_now_iso)


class HuggingFaceArtifact(BaseModel):
    schema_version: str = SCHEMA_VERSION
    repo_id: str
    repo_type: str  # model, dataset, space
    owner: str
    private: bool = True
    tags: List[str] = Field(default_factory=list)
    sha: Optional[str] = None
    downloads: int = 0
    likes: int = 0
    programme: Programme = Programme.SHARED
    disposition: RepoDisposition = RepoDisposition.PENDING_INSPECTION
    discovered_at: str = Field(default_factory=utc_now_iso)


class SonapseTelemetry(BaseModel):
    neuron_count: Optional[int] = None
    active_neuron_count: Optional[int] = None
    synapse_count: Optional[int] = None
    connection_density: Optional[float] = None
    ei_balance: Optional[float] = None
    mean_firing_rate: Optional[float] = None
    synchrony_index: Optional[float] = None
    effective_dimensionality: Optional[float] = None
    plasticity_events: Optional[int] = None
    pruned_synapses: Optional[int] = None
    neurogenesis_events: Optional[int] = None
    graft_count: Optional[int] = None
    homeostatic_stability: Optional[float] = None
    memory_retention_score: Optional[float] = None
    prediction_error: Optional[float] = None
    imagination_accuracy: Optional[float] = None
    connectome_stability: Optional[float] = None


class SupermixTelemetry(BaseModel):
    train_loss: Optional[float] = None
    val_loss: Optional[float] = None
    test_accuracy: Optional[float] = None
    benchmark_score: Optional[float] = None
    dataset_exposures: Optional[int] = None
    grad_norm: Optional[float] = None
    learning_rate: Optional[float] = None
    parameter_count: Optional[int] = None
    active_parameter_count: Optional[int] = None
    expert_utilisation_entropy: Optional[float] = None
    expert_disagreement: Optional[float] = None
    forgetting_rate: Optional[float] = None
    inference_latency_ms: Optional[float] = None
    throughput_samples_sec: Optional[float] = None
    peak_memory_mb: Optional[float] = None
    checkpoint_size_bytes: Optional[int] = None


class ExperimentManifest(BaseModel):
    schema_version: str = SCHEMA_VERSION
    experiment_id: str
    parent_experiment_ids: List[str] = Field(default_factory=list)
    project_id: str
    programme: Programme
    repository_url: str
    git_revision: Optional[str] = None
    source_modified: bool = False
    adapter_version: str = "0.1.0"
    protocol: str = "standard"
    hypothesis: Optional[str] = None
    architecture_identity: str
    dataset_identity: Optional[str] = None
    dataset_revision: Optional[str] = None
    training_config: Dict[str, Any] = Field(default_factory=dict)
    random_seed: Optional[int] = None
    baseline_identity: Optional[str] = None
    hardware_info: Dict[str, Any] = Field(default_factory=dict)
    dependency_versions: Dict[str, str] = Field(default_factory=dict)
    start_timestamp: str = Field(default_factory=utc_now_iso)
    end_timestamp: Optional[str] = None
    status: ExperimentStatus = ExperimentStatus.QUEUED
    runtime_tier: RuntimeTier = RuntimeTier.SMOKE
    computational_budget: Dict[str, Any] = Field(default_factory=dict)
    training_steps: int = 0
    environment_interactions: int = 0
    evaluation_metrics: Dict[str, float] = Field(default_factory=dict)
    metric_definitions: Dict[str, str] = Field(default_factory=dict)
    sonapse_telemetry: Optional[SonapseTelemetry] = None
    supermix_telemetry: Optional[SupermixTelemetry] = None
    raw_artifact_refs: List[str] = Field(default_factory=list)
    checkpoint_refs: List[str] = Field(default_factory=list)
    statistical_results: Dict[str, Any] = Field(default_factory=dict)
    failure_classifications: List[str] = Field(default_factory=list)
    known_limitations: List[str] = Field(default_factory=list)
    evidence_quality: EvidenceQuality = EvidenceQuality.REPRODUCIBLE_EXPERIMENT
    integrity_hash: Optional[str] = None


class CheckpointManifest(BaseModel):
    schema_version: str = SCHEMA_VERSION
    checkpoint_id: str
    experiment_id: str
    project_id: str
    programme: Programme
    file_path: Optional[str] = None
    format: str  # safetensors, torch_weights_only, npz, json, scx
    sha256: str
    size_bytes: int
    retention_tag: str = "latest"  # initial, latest, best, milestone, failure_adjacent, final, historical
    step: int = 0
    metric_name: Optional[str] = None
    metric_value: Optional[float] = None
    verified: bool = False
    local_available: bool = True
    uploaded_to_hf: bool = False
    hf_repo_id: Optional[str] = None
    remote_path: Optional[str] = None
    remote_revision: Optional[str] = None
    created_at: str = Field(default_factory=utc_now_iso)


class MechanismRecord(BaseModel):
    schema_version: str = SCHEMA_VERSION
    mechanism_id: str
    name: str
    programme: Programme
    description: str
    originating_projects: List[str] = Field(default_factory=list)
    implementation_refs: List[str] = Field(default_factory=list)
    mathematical_definition: Optional[str] = None
    compatibility_constraints: List[str] = Field(default_factory=list)
    supporting_experiment_ids: List[str] = Field(default_factory=list)
    known_failures: List[str] = Field(default_factory=list)
    computational_cost_notes: str = ""
    scientific_confidence: str = "preliminary"
    candidate_improvements: List[str] = Field(default_factory=list)


class FailureRecord(BaseModel):
    schema_version: str = SCHEMA_VERSION
    failure_id: str
    experiment_id: str
    project_id: str
    architecture_identity: str
    failure_type: str
    severity: str = "medium"
    description: str
    configuration_factors: Dict[str, Any] = Field(default_factory=dict)
    git_revision: Optional[str] = None
    proposed_diagnostic: str = ""
    detected_at: str = Field(default_factory=utc_now_iso)


class HypothesisRecord(BaseModel):
    schema_version: str = SCHEMA_VERSION
    hypothesis_id: str
    programme: Programme
    title: str
    statement: str
    supporting_experiment_ids: List[str] = Field(default_factory=list)
    contradictory_experiment_ids: List[str] = Field(default_factory=list)
    confidence: str = "exploratory"
    proposed_test_protocol: str = ""
    status: str = "proposed"
    created_at: str = Field(default_factory=utc_now_iso)


class PaperRecord(BaseModel):
    schema_version: str = SCHEMA_VERSION
    paper_id: str
    title: str
    programme: Programme
    epistemic_status: str  # established_principle, engineering_abstraction, preliminary_finding, hypothesis, speculative
    abstract: str
    file_path: str
    supporting_experiment_ids: List[str] = Field(default_factory=list)
    source_url: Optional[str] = None
    license: str = "Research-Internal"
    limitations: List[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=utc_now_iso)
