"""Configuration, resource profiles, and seed registries for NEXUS."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional

import yaml
from pydantic import BaseModel, Field


class ResourceProfile(BaseModel):
    """Hardware and storage-constrained execution profile (units in GiB = 1024^3 bytes)."""

    profile: str = "surface_pro"
    max_concurrent_experiments: int = 1
    workspace_limit_gb: float = 15.0
    minimum_free_disk_gb: float = 15.0
    resume_hysteresis_gib: float = 0.5
    warm_cache_limit_gb: float = 2.0
    target_cpu_percent: float = 65.0
    max_daily_compute_hours: float = 8.0
    auto_checkpoint: bool = True
    automatic_resume: bool = True
    auto_upload: bool = True
    verified_archive_before_cleanup: bool = True
    delete_uncommitted_files: bool = False
    delete_unarchived_results: bool = False
    allow_paid_cloud_compute: bool = False
    allow_publication_without_review: bool = False


class NexusConfig(BaseModel):
    """Top-level NEXUS configuration."""

    root_dir: Path = Field(default_factory=lambda: Path(os.environ.get("NEXUS_HOME", Path.cwd())))
    github_owner: str = "kai9987kai"
    hf_owner: str = "Kai9987kai"
    default_private_hf: bool = True
    resource_profile: ResourceProfile = Field(default_factory=ResourceProfile)

    @property
    def data_dir(self) -> Path:
        return self.root_dir / "data"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "nexus.db"

    @property
    def registry_dir(self) -> Path:
        return self.data_dir / "registry"

    @property
    def reports_dir(self) -> Path:
        return self.data_dir / "reports"

    @property
    def evidence_dir(self) -> Path:
        return self.data_dir / "evidence"

    @property
    def checkpoints_dir(self) -> Path:
        return self.data_dir / "checkpoints"

    @property
    def workspaces_dir(self) -> Path:
        return self.data_dir / "workspaces"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def papers_dir(self) -> Path:
        return self.data_dir / "papers"

    @property
    def contexts_dir(self) -> Path:
        return self.data_dir / "contexts"

    @property
    def pause_flag_path(self) -> Path:
        return self.data_dir / "PAUSE_REQUESTED"

    def ensure_dirs(self) -> None:
        for d in (
            self.data_dir,
            self.registry_dir,
            self.reports_dir,
            self.evidence_dir,
            self.checkpoints_dir,
            self.workspaces_dir,
            self.cache_dir,
            self.papers_dir,
            self.contexts_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)

    def save(self, path: Optional[Path] = None) -> Path:
        target = path or (self.root_dir / "nexus.yaml")
        payload = self.model_dump(mode="json")
        payload["root_dir"] = str(self.root_dir)
        target.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "NexusConfig":
        env_home = os.environ.get("NEXUS_HOME")
        base = Path(env_home) if env_home else Path.cwd()
        cfg_path = path or (base / "nexus.yaml")
        if cfg_path.exists():
            raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
            if "root_dir" in raw:
                raw["root_dir"] = Path(raw["root_dir"])
            return cls(**raw)
        return cls(root_dir=base)


HF_PROVISION_REPOS: List[Dict[str, str]] = [
    # Dataset repositories
    {"repo_id": "Kai9987kai/SONAPSE-EVIDENCE", "repo_type": "dataset", "programme": "sonapse", "purpose": "Connectome experiments and scientific evidence"},
    {"repo_id": "Kai9987kai/SUPERMIX-EVIDENCE", "repo_type": "dataset", "programme": "supermix", "purpose": "Machine-learning experiments and training evidence"},
    {"repo_id": "Kai9987kai/SONAPSE-RESEARCH", "repo_type": "dataset", "programme": "sonapse", "purpose": "Connectome papers, reports and hypotheses"},
    {"repo_id": "Kai9987kai/SUPERMIX-RESEARCH", "repo_type": "dataset", "programme": "supermix", "purpose": "Machine-learning papers, reports and hypotheses"},
    {"repo_id": "Kai9987kai/NEXUS-CROSSRESEARCH", "repo_type": "dataset", "programme": "cross_research", "purpose": "Combined findings and cross-programme experiments"},
    {"repo_id": "Kai9987kai/NEXUS-RESEARCH-PAPERS", "repo_type": "dataset", "programme": "shared", "purpose": "Unified scientific publication catalogue"},
    {"repo_id": "Kai9987kai/NEXUS-REGISTRY", "repo_type": "dataset", "programme": "shared", "purpose": "Global research and artifact registry"},
    # Model repositories
    {"repo_id": "Kai9987kai/SONAPSE-CHECKPOINTS", "repo_type": "model", "programme": "sonapse", "purpose": "Compatible trained connectomes and neural state snapshots"},
    {"repo_id": "Kai9987kai/SUPERMIX-CHECKPOINTS", "repo_type": "model", "programme": "supermix", "purpose": "Selected machine-learning checkpoints and trained artifacts"},
    # Hugging Face Spaces
    {"repo_id": "Kai9987kai/SONAPSE-OBSERVATORY", "repo_type": "space", "programme": "sonapse", "purpose": "Interactive connectome research explorer"},
    {"repo_id": "Kai9987kai/SUPERMIX-OBSERVATORY", "repo_type": "space", "programme": "supermix", "purpose": "Interactive model research explorer"},
    {"repo_id": "Kai9987kai/NEXUS-OBSERVATORY", "repo_type": "space", "programme": "cross_research", "purpose": "Unified cross-research observatory"},
]

SONAPSE_SEED_REPOS: Dict[str, List[str]] = {
    "core_sonapse": [
        "Sonapse-LAB", "sonapse-evo", "SONAPSE-MORPHOGENESIS", "SONAPSE-ORIGIN",
        "SONAPSE-FRACTAL", "SONAPSE-CONNECTOME", "SONAPSE-ONEIRIS",
        "SONAPSE-RECURSION", "SONAPSE-SYMBIOSIS", "SONAPSE-SPECTRA", "SONAPSE-SCX",
    ],
    "new_gen_connectome": [
        "CORTEX-ECCNR", "NEURO-VIRTUAL", "NEUROWEAVE-N1", "SYNAPSE-X", "Evolution-Paradox",
    ],
    "neural_arch_and_graft": [
        "NEUROWEAVE-LAB", "NEUROWEAVE-ANALOG", "NEUROGRAFT", "Two-Soma-Neuron-Lab",
        "Graft-brain", "ODDITY-LAB", "Neuro-Forge", "NeuroPulse-CableLab",
        "Hybrid-Super-Brain-Simulation", "NeuroDSL-Infinity-Studio",
        "NeuroDSL-Infinity-Studio2", "NeuroFusion-Reactor", "Neural-Network-Playground",
    ],
    "connectomics_and_bio": [
        "SYNAPSE-ATLAS", "FLY-DIAMOND-NEXUS", "Arm-Nerve-Simulation",
        "Adaptive-Brain-Stim-Lab", "BIOLAB", "Bio-experiments",
        "MVM-Metabolic-Virtual-Machine", "NexusBioTwin",
    ],
    "memory_cognition_regen": [
        "Mnemorph", "MEMORY-CARRIER-OBSERVATORY", "GhostInTheMachine", "morpheus",
        "RSI-Laboratory", "Reflect-Cognitive-Studio", "UnifiedThinkingEngine",
        "Neuro-Visual-Synth-Lab", "MindScapes", "Neuraword",
    ],
    "developmental_embodied": [
        "Evo-OMEGA", "GenesisEngine", "NEUROHIVE", "OMNIS-COGNITIVE", "DIAMOND-SIM",
        "3d-animal-simulator-Hybrid-Agent", "Combined-Agents", "Agent-Mouse-Simulation",
        "NeuroEvolution-Simulation", "EvolvedNeuralNetworks", "Ecosim-Hivemind",
        "Ecosystem-Simulator-Experimental-Adaptive", "Hyper-EvoBlob-Simulation",
    ],
    "reliability_causal_interop": [
        "FAULTLINE", "CROSSWIRE", "CausalTrace-Lab", "COUNTERFORM", "Causeway", "TESSERA",
    ],
}

SUPERMIX_SEED_REPOS: Dict[str, List[str]] = {
    "core_supermix": [
        "Supermix", "Supermix-Poseidon", "Supermix-Aether", "Supermix-Tether",
        "Supermix-expanse", "Supermix-Expanse-v2", "supermix-archimedes", "SUPERMIX-ANTIPODE",
    ],
    "related_ml_cognitive": [
        "prometheus-alpha", "Graft-brain", "NEUROGRAFT", "OMNIS-COGNITIVE",
        "FAULTLINE", "CROSSWIRE", "RSI-Laboratory", "UnifiedThinkingEngine",
        "MultiModalFusion", "Hybrid-Intel-Studio", "OmniForge", "ChatBot-Trainer",
        "Omega-Chat", "AI-Dem-Lab", "Bot-research-lab", "HYPERION-20",
        "Num-Network", "CIFAR-100", "EvolvedNeuralNetworks",
        "NeuroEvolution-Simulation", "Neural-Network-Playground", "NexusSearch",
        "Neuro-Visual-Synth-Lab", "Visual-Sequence-Synthesizer", "CORTEX-ECCNR",
        "SONAPSE-SYMBIOSIS", "SONAPSE-SPECTRA", "SYNAPSE-X",
    ],
}

SONAPSE_INTERNAL_MODULES: List[str] = [
    "SONAPSE-FOUNDRY", "SONAPSE-CHIMERA", "SONAPSE-HYPERSPACE", "SONAPSE-AFFECT",
    "SONAPSE-CURIOSITY", "SONAPSE-ARCHITECT", "SONAPSE-SENTINEL", "CausalScope",
    "Dual-soma axonal grafts", "Multiplexed neural memory", "Artificial sensory systems",
    "Multi-compartment neural systems", "Synthetic organelles",
    "Developmental connectome discovery", "Computational imagination",
    "Recursive neural simulation", "Neural substrate virtualisation",
    "Multi-connectome symbiosis",
]

SUPERMIX_MODEL_FAMILIES: List[str] = [
    "SUPERMIX", "ChampionNet", "Omni Collective", "Archimedes", "Expanse",
    "Poseidon", "Tidal", "Aether", "Tether", "Antipode", "FlyCore",
    "MiMoMix", "NexusMiMo", "NeuroWave-X", "Diffusion-of-Thought",
]

DISCOVERY_KEYWORDS: List[str] = [
    "sonapse", "synapse", "supermix", "connectome", "neuron", "neural",
    "neuromorphic", "graft", "plasticity", "cognition", "memory", "imagination",
    "evolution", "training", "distillation", "specialist", "reasoning", "agent",
    "neurogenesis", "morphogenesis", "embodied", "regenerative", "multimodal",
    "architecture", "benchmark", "experiment", "checkpoint", "learning",
    "cortex", "neuro", "faultline", "crosswire", "omnis", "causal", "genesis",
]
