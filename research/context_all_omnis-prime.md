# NEXUS Research Context Package (`all_omnis-prime`)
Generated: `2026-11-28T22:09:47.679217+00:00` | Target: `omnis-prime`

## Executive Summary
- Projects: 266 | Experiments: 1625 (Failed: 44) | Failure Diagnostics: 31 | Mechanisms: 25

## Key Mechanisms
- **Dual-Soma Axonal Grafts & Dendritic Integration** (`mech_sonapse_dual_soma`, confidence=`preliminary`): Two-compartment soma/dendrite state integration enabling local temporal memory buffering.
- **Homeostatic Structural Plasticity & Pruning/Neurogenesis** (`mech_sonapse_homeostatic_plasticity`, confidence=`preliminary`): Hebbian error-modulated weight updates paired with firing-rate homeostatic scaling, magnitude pruning, and sparse regrowth.
- **SONAPSE-SCX Connectome State Exchange** (`mech_sonapse_scx_exchange`, confidence=`engineering_abstraction`): Portable, content-hashed connectome snapshot representation for lineage tracking and cross-lab replay.
- **Computational Imagination & Internal Rollout** (`mech_sonapse_imagination`, confidence=`exploratory`): Internal world-state rollout for predictive error minimisation and planning.
- **Specialist Mixture-of-Experts Routing** (`mech_supermix_moe_routing`, confidence=`preliminary`): Softmax-gated specialist sub-networks with router entropy monitoring to detect routing collapse.
- **Model Grafting & Tethered Continuation** (`mech_supermix_tether_graft`, confidence=`preliminary`): Attaching and fine-tuning specialist modules onto existing checkpoints without overwriting validated weights.
- **Antipode Failure-Guided Diagnostics** (`mech_supermix_antipode_failure`, confidence=`preliminary`): Systematic preservation and diagnostic analysis of failed training runs, correlated specialist errors, and regressions.
- **Dual-Soma / Multi-Compartment Dendrites** (`mech_dual_soma_dendrite`, confidence=`preliminary`): Multi-compartment soma/dendrite integration for local temporal buffering.
- **Neuromodulatory Gating** (`mech_neuromodulation`, confidence=`preliminary`): Global/regional modulatory signals (dopamine/serotonin/ACh analogues) regulating plasticity.
- **Connectome Exchange (SCX)** (`mech_connectome_scx`, confidence=`preliminary`): Portable connectome serialisation and structural lineage exchange.
- **Developmental Morphogenesis** (`mech_morphogenesis`, confidence=`preliminary`): Self-organising developmental growth rules for neural topology.
- **Failure-Guided / Antipode Learning** (`mech_failure_guided`, confidence=`preliminary`): Using correlated errors, negative results, and adversarial diagnostics to guide updates.
- **Structural Pruning & Neurogenesis** (`mech_structural_pruning`, confidence=`preliminary`): Dynamic synapse/neuron elimination and regrowth during development.
- **Neural & Axonal Grafting** (`mech_axonal_graft`, confidence=`preliminary`): Cross-network or cross-connectome grafting of neural sub-circuits.
- **Computational Imagination & Rollout** (`mech_computational_imagination`, confidence=`preliminary`): Internal generative simulation / dream / oneiric rollout for planning.

## Experiment Evidence (with Provenance)
- `exp_supermix_137_320048e8` [completed / controlled_experiment] arch=`supermix_moe_continual` seed=`137` metrics={'train_loss': 0.000366, 'val_loss': 0.5586, 'test_accuracy': 0.81, 'expert_utilisation_entropy': 0.972669} src=`https://github.com/kai9987kai/SUPERMIX-central`
- `exp_supermix_42_a6ad6cc9` [completed / controlled_experiment] arch=`supermix_moe_continual` seed=`42` metrics={'train_loss': 0.000372, 'val_loss': 0.629843, 'test_accuracy': 0.83, 'expert_utilisation_entropy': 0.983318} src=`https://github.com/kai9987kai/SUPERMIX-central`
- `exp_sonapse_137_b1a046bb` [completed / controlled_experiment] arch=`sonapse_connectome_plasticity` seed=`137` metrics={'prediction_error': 0.005059, 'memory_retention_score': 0.995581, 'connectome_stability': 0.953335, 'connection_density': 0.920213} src=`https://github.com/kai9987kai/SONAPSE-central`
- `exp_sonapse_42_ae48a76b` [completed / controlled_experiment] arch=`sonapse_connectome_plasticity` seed=`42` metrics={'prediction_error': 0.001971, 'memory_retention_score': 0.996989, 'connectome_stability': 0.978985, 'connection_density': 0.975177} src=`https://github.com/kai9987kai/SONAPSE-central`
- `sim_html_NeuroPulse-CableLab_42_783f0a` [completed / reproducible_experiment] arch=`NeuroPulse-CableLab` seed=`42` metrics={'sim_xplicit_axial_stability_index': 0.06, 'sim_at_x': 0.0, 'sim_insert_example_clear_compiled': 7.0, 'sim_chirp': 1.0, 'sim_noise': 1.0, 'sim_off': 1.0, 'sim_pulse': 1.0, 'sim_ramp': 1.0, 'sim_rate': 0.0, 'sim_gates_phi': 1.0, 'has_research_bridge': 0.0, 'canvas_count': 15.0, 'svg_count': 0.0, 'console_errors': 0.0} src=`https://github.com/kai9987kai/NeuroPulse-CableLab`
- `sim_html_FLY-DIAMOND-NEXUS_42_9e5d1f` [completed / reproducible_experiment] arch=`FLY-DIAMOND-NEXUS` seed=`42` metrics={'has_research_bridge': 0.0, 'canvas_count': 17.0, 'svg_count': 0.0, 'console_errors': 0.0} src=`https://github.com/kai9987kai/FLY-DIAMOND-NEXUS`
- `sim_html_ODDITY-LAB_42_2b21d0` [completed / reproducible_experiment] arch=`ODDITY-LAB` seed=`42` metrics={'sim_target': 1.0, 'sim_event_ledger_config_fnv32': 337.0, 'sim_aa4ba_t': 28.0, 'sim_paired_replication_completed': 8.0, 'has_research_bridge': 0.0, 'canvas_count': 3.0, 'svg_count': 0.0, 'console_errors': 0.0} src=`https://github.com/kai9987kai/ODDITY-LAB`
- `sim_html_NEUROWEAVE-LAB_42_246ce4` [completed / reproducible_experiment] arch=`NEUROWEAVE-LAB` seed=`42` metrics={'sim_nt_event_log_session_trace_10': 7.0, 'sim_system_disable_all_candidate': 31.0, 'has_research_bridge': 0.0, 'canvas_count': 3.0, 'svg_count': 0.0, 'console_errors': 0.0} src=`https://github.com/kai9987kai/NEUROWEAVE-LAB`
- `sim_html_SONAPSE-FRACTAL_42_116771` [completed / reproducible_experiment] arch=`SONAPSE-FRACTAL` seed=`42` metrics={'sim_y_953_day_08': 4.0, 'sim_connectome_built': 160.0, 'sim_world_regenerated': 330.0, 'has_research_bridge': 0.0, 'canvas_count': 3.0, 'svg_count': 0.0, 'console_errors': 0.0} src=`https://github.com/kai9987kai/SONAPSE-FRACTAL`
- `sim_html_Two-Soma-Neuron-Lab_42_4cd27f` [completed / reproducible_experiment] arch=`Two-Soma-Neuron-Lab` seed=`42` metrics={'sim_ungated_graft': 1.0, 'sim_ungated_ablation_sets_g': 1.0, 'has_research_bridge': 0.0, 'canvas_count': 2.0, 'svg_count': 2.0, 'console_errors': 0.0} src=`https://github.com/kai9987kai/Two-Soma-Neuron-Lab`
- `mod_OmniForge_42_b15546` [completed / reproducible_experiment] arch=`OmniForge` seed=`42` metrics={} src=`https://github.com/kai9987kai/OmniForge`
- `mod_Supermix-Tether_42_213d28` [completed / reproducible_experiment] arch=`Supermix-Tether` seed=`42` metrics={} src=`https://github.com/kai9987kai/Supermix-Tether`
- `mod_NexusBioTwin_42_b47418` [completed / reproducible_experiment] arch=`NexusBioTwin` seed=`42` metrics={} src=`https://github.com/kai9987kai/NexusBioTwin`
- `mod_NEURO-VIRTUAL_42_b6717b` [failed / negative_result] arch=`NEURO-VIRTUAL` seed=`42` metrics={} src=`https://github.com/kai9987kai/NEURO-VIRTUAL`
- `mod_GenesisEngine_42_158f43` [failed / negative_result] arch=`GenesisEngine` seed=`42` metrics={} src=`https://github.com/kai9987kai/GenesisEngine`
- `mod_morpheus_42_29b315` [completed / reproducible_experiment] arch=`morpheus` seed=`42` metrics={} src=`https://github.com/kai9987kai/morpheus`
- `mod_SONAPSE-ONEIRIS_42_be60b5` [completed / reproducible_experiment] arch=`SONAPSE-ONEIRIS` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-ONEIRIS`
- `mod_SONAPSE-CONNECTOME_42_1dbe87` [completed / reproducible_experiment] arch=`SONAPSE-CONNECTOME` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-CONNECTOME`
- `mod_SONAPSE-SCX_42_86b97f` [completed / reproducible_experiment] arch=`SONAPSE-SCX` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-SCX`
- `mod_SONAPSE-ORIGIN_42_c8aff4` [completed / reproducible_experiment] arch=`SONAPSE-ORIGIN` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-ORIGIN`

## Failures & Negative Results
- `execution_failure` in `orig_SONAPSE-CONNECTOME_42_cfc04b`: Exit code 1: eback (most recent call last):
  File "C:\Users\kai99\Desktop\kjk\data\workspaces\orig_SONAPSE-CONNECTOME_42_cfc04b\repo\sonapse_connectome\experiments\benchmark.py", line 9, in <module>
    from ..brain.atlas import AnatomicalAtlas
ImportError: attempted relative import with no known parent package
- `execution_failure` in `orig_SONAPSE-ONEIRIS_42_1aeaa2`: Exit code 1: Traceback (most recent call last):
  File "C:\Users\kai99\Desktop\kjk\data\workspaces\orig_SONAPSE-ONEIRIS_42_1aeaa2\repo\sonapse_oneiris\train.py", line 4, in <module>
    from .world import Arena, ACTIONS, frame
ImportError: attempted relative import with no known parent package
- `execution_failure` in `orig_SONAPSE-ORIGIN_42_e9f920`: Exit code 1: Traceback (most recent call last):
  File "C:\Users\kai99\Desktop\kjk\data\workspaces\orig_SONAPSE-ORIGIN_42_e9f920\repo\sonapse_origin\cli.py", line 8, in <module>
    from .experiments import (
ImportError: attempted relative import with no known parent package
- `execution_failure` in `orig_SONAPSE-SCX_42_983e24`: Exit code 1: Traceback (most recent call last):
  File "C:\Users\kai99\Desktop\kjk\data\workspaces\orig_SONAPSE-SCX_42_983e24\repo\src\sonapse_scx\cli.py", line 16, in <module>
    from . import __version__
ImportError: attempted relative import with no known parent package
- `runtime_exception` in `orig_Supermix_42_ca7ba2`: Command '['git', 'clone', '--depth', '1', '--single-branch', 'https://github.com/kai9987kai/Supermix', 'C:\\Users\\kai99\\Desktop\\kjk\\data\\workspaces\\orig_Supermix_42_ca7ba2\\repo']' timed out after 90 seconds
- `execution_failure` in `orig_SUPERMIX-ANTIPODE_42_c98ebe`: Exit code 1: Usage: python scripts/commit_review_batches.py <authored_json_path>
- `execution_failure` in `orig_supermix-archimedes_42_89b824`: Git clone failed: Cloning into 'C:\Users\kai99\Desktop\kjk\data\workspaces\orig_supermix-archimedes_42_89b824\repo'...
Filtering content: 100% (1/1)
Downloading models/supermix-v93/data/malecns_hemispheres_384.npz (721
- `execution_failure` in `orig_Supermix-expanse_42_47cb52`: Exit code 1: ^^
  File "C:\Users\kai99\AppData\Local\Programs\Python\Python312\Lib\site-packages\torch\serialization.py", line 776, in __init__
    super().__init__(open(name, mode))  # noqa: SIM115
                     ^^^^^^^^^^^^^^^^
FileNotFoundError: [Errno 2] No such file or directory: 'champion_model.pth'
- `execution_failure` in `orig_Supermix-Expanse-v2_42_6b4f60`: Exit code 1: ^^
  File "C:\Users\kai99\AppData\Local\Programs\Python\Python312\Lib\site-packages\torch\serialization.py", line 776, in __init__
    super().__init__(open(name, mode))  # noqa: SIM115
                     ^^^^^^^^^^^^^^^^
FileNotFoundError: [Errno 2] No such file or directory: 'champion_model.pth'
- `execution_failure` in `orig_Supermix-Tether_42_dec69e`: Exit code 1: Traceback (most recent call last):
  File "C:\Users\kai99\Desktop\kjk\data\workspaces\orig_Supermix-Tether_42_dec69e\repo\tether\experiment.py", line 22, in <module>
    from . import __version__
ImportError: attempted relative import with no known parent package
- `execution_failure` in `orig_GenesisEngine_42_02bc64`: Exit code 1: Traceback (most recent call last):
  File "C:\Users\kai99\Desktop\kjk\data\workspaces\orig_GenesisEngine_42_02bc64\repo\src\genesis\cli.py", line 8, in <module>
    from . import __version__
ImportError: attempted relative import with no known parent package
- `execution_failure` in `orig_morpheus_42_c99315`: Exit code 1: Traceback (most recent call last):
  File "C:\Users\kai99\Desktop\kjk\data\workspaces\orig_morpheus_42_c99315\repo\src\morpheus\train.py", line 24, in <module>
    from . import anatomy
ImportError: attempted relative import with no known parent package
- `execution_failure` in `orig_NEURO-VIRTUAL_42_5f988f`: Exit code 1: Traceback (most recent call last):
  File "C:\Users\kai99\Desktop\kjk\data\workspaces\orig_NEURO-VIRTUAL_42_5f988f\repo\src\neuro_virtual\cli.py", line 10, in <module>
    from .runner import run_experiment_stage
ImportError: attempted relative import with no known parent package
- `execution_failure` in `orig_NEUROWEAVE-N1_42_b3e073`: Exit code 2: usage: cli.py [-h] {smoke,pilot,primary,dashboard} ...
cli.py: error: the following arguments are required: cmd
- `execution_failure` in `orig_NexusBioTwin_42_1fc56f`: Exit code 1: Traceback (most recent call last):
  File "C:\Users\kai99\Desktop\kjk\data\workspaces\orig_NexusBioTwin_42_1fc56f\repo\src\nexusbiotwin\cli.py", line 6, in <module>
    from .compiler import compile_mission, load_mission, write_run
ImportError: attempted relative import with no known parent package

## Active Hypotheses
- `hyp_cross_homeostatic_moe_8faa65`: Applying SONAPSE-style homeostatic activity regulation to SUPERMIX specialist routers may reduce catastrophic forgetting and routing collapse without increasing active parameter count. (supporting=['exp_sonapse_137_0a52e779', 'exp_sonapse_42_6d88c165', 'exp_supermix_137_5978fd47', 'exp_supermix_42_45d66244'])
- `hyp_cross_homeostatic_moe_79353e`: Applying SONAPSE-style homeostatic activity regulation to SUPERMIX specialist routers may reduce catastrophic forgetting and routing collapse without increasing active parameter count. (supporting=['orig_NexusBioTwin_42_1fc56f', 'orig_NEUROWEAVE-N1_42_b3e073', 'orig_NEURO-VIRTUAL_42_5f988f', 'orig_OmniForge_42_479b09', 'orig_Omega-Chat_42_e6417a'])
- `hyp_sonapse_dual_soma_homeostasis`: Enabling dual-soma dendritic state integration alongside periodic synaptic pruning and homeostatic firing-rate scaling maintains connectome stability while improving associative recall. (supporting=['exp_sonapse_2026_8ab6fce5', 'exp_sonapse_137_1d90295f', 'exp_sonapse_42_44b8f0cd', 'html_NeuroPulse-CableLab_42', 'orig_SONAPSE-RECURSION_42_12732c'])
- `hyp_supermix_router_entropy`: Maintaining normalised expert utilisation entropy above 0.7 prevents specialist routing collapse and reduces validation loss variance across seeds. (supporting=['exp_supermix_2026_f88cf293', 'exp_supermix_137_476bad83', 'exp_supermix_42_3a36b9e0', 'orig_NexusSearch_42_a1bfa5', 'orig_Supermix-Poseidon_42_295b21'])
- `hyp_cross_homeostatic_moe_a87e31`: Applying SONAPSE-style homeostatic activity regulation to SUPERMIX specialist routers may reduce catastrophic forgetting and routing collapse without increasing active parameter count. (supporting=['exp_sonapse_2026_8ab6fce5', 'exp_sonapse_137_1d90295f', 'exp_sonapse_42_44b8f0cd', 'exp_supermix_2026_f88cf293', 'exp_supermix_137_476bad83'])

## OMNIS-PRIME Cross-Programme Synthesis
{
  "validated_sonapse_mechanisms": [
    "Dual-Soma Axonal Grafts & Dendritic Integration",
    "Homeostatic Structural Plasticity & Pruning/Neurogenesis",
    "SONAPSE-SCX Connectome State Exchange",
    "Computational Imagination & Internal Rollout",
    "Dual-Soma / Multi-Compartment Dendrites",
    "Neuromodulatory Gating",
    "Connectome Exchange (SCX)",
    "Developmental Morphogenesis",
    "Structural Pruning & Neurogenesis",
    "Neural & Axonal Grafting",
    "Computational Imagination & Rollout",
    "Homeostatic Synaptic Scaling",
    "STDP & Hebbian Plasticity",
    "Neural Oscillations & Synchrony",
    "Metabolic / Energy Virtualisation"
  ],
  "validated_supermix_mechanisms": [
    "Specialist Mixture-of-Experts Routing",
    "Model Grafting & Tethered Continuation",
    "Antipode Failure-Guided Diagnostics",
    "Failure-Guided / Antipode Learning",
    "Multimodal Representation Fusion",
    "Mixture-of-Experts (MoE) Routing",
    "Knowledge Distillation & Grafting"
  ],
  "shared_mechanisms": [
    "Causal Tracing & Faultline Diagnostics",
    "Continual Learning & Experience Replay",
    "Neuroevolution & Genetic Search"
  ],
  "future_evidence_banks": [
    "GENESIS-EVIDENCE",
    "MNEMOS-EVIDENCE",
    "AEGIS-EVIDENCE",
    "BIOS-EVIDENCE",
    "SIGNAL-EVIDENCE",
    "MECHANICA-EVIDENCE"
  ],
  "caution": "Do not combine mechanisms without controlled additive/antagonistic ablation experiments."
}