"""SONAPSE-CENTRAL mechanism registry and programme integration."""

from __future__ import annotations

from typing import List

from nexus_research.config import NexusConfig
from nexus_research.schemas import MechanismRecord, Programme
from nexus_research.storage import NexusStore

SONAPSE_MECHANISMS: List[MechanismRecord] = [
    MechanismRecord(
        mechanism_id="mech_sonapse_dual_soma",
        name="Dual-Soma Axonal Grafts & Dendritic Integration",
        programme=Programme.SONAPSE,
        description="Two-compartment soma/dendrite state integration enabling local temporal memory buffering.",
        originating_projects=["Two-Soma-Neuron-Lab", "NEUROGRAFT", "Graft-brain"],
        compatibility_constraints=["Requires matched state dimensionality across grafted compartments."],
        computational_cost_notes="O(N) additional elementwise state update per step.",
        scientific_confidence="preliminary",
        candidate_improvements=["Test gated dendritic decay rates across extended horizons."],
    ),
    MechanismRecord(
        mechanism_id="mech_sonapse_homeostatic_plasticity",
        name="Homeostatic Structural Plasticity & Pruning/Neurogenesis",
        programme=Programme.SONAPSE,
        description="Hebbian error-modulated weight updates paired with firing-rate homeostatic scaling, magnitude pruning, and sparse regrowth.",
        originating_projects=["Sonapse-LAB", "sonapse-evo", "SONAPSE-MORPHOGENESIS"],
        compatibility_constraints=["Requires excitatory/inhibitory sign preservation during regrowth."],
        computational_cost_notes="O(N^2) dense or O(E) sparse per plasticity step.",
        scientific_confidence="preliminary",
        candidate_improvements=["Compare against fixed-topology baselines at equal parameter counts."],
    ),
    MechanismRecord(
        mechanism_id="mech_sonapse_scx_exchange",
        name="SONAPSE-SCX Connectome State Exchange",
        programme=Programme.SONAPSE,
        description="Portable, content-hashed connectome snapshot representation for lineage tracking and cross-lab replay.",
        originating_projects=["SONAPSE-SCX", "SONAPSE-CONNECTOME", "SYNAPSE-ATLAS"],
        compatibility_constraints=["Requires schema version validation before deserialization."],
        computational_cost_notes="Negligible I/O overhead.",
        scientific_confidence="engineering_abstraction",
    ),
    MechanismRecord(
        mechanism_id="mech_sonapse_imagination",
        name="Computational Imagination & Internal Rollout",
        programme=Programme.SONAPSE,
        description="Internal world-state rollout for predictive error minimisation and planning.",
        originating_projects=["SONAPSE-ONEIRIS", "SONAPSE-RECURSION", "MindScapes"],
        compatibility_constraints=["Requires calibrated internal transition model to avoid compounding rollout drift."],
        scientific_confidence="exploratory",
    ),
]


def register_sonapse_programme(config: NexusConfig | None = None) -> int:
    cfg = config or NexusConfig.load()
    store = NexusStore(cfg)
    for mech in SONAPSE_MECHANISMS:
        store.upsert_mechanism(mech)
    return len(SONAPSE_MECHANISMS)
