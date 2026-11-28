# NEXUS Research Context Package (`sonapse_general`)
Generated: `2026-11-28T20:11:51.387709+00:00` | Target: `sonapse`

## Executive Summary
- Projects: 52 | Experiments: 62 | Mechanisms: 15 | Failures: 18

## Key Mechanisms
- **Dual-Soma Axonal Grafts & Dendritic Integration** (`mech_sonapse_dual_soma`, confidence=`preliminary`): Two-compartment soma/dendrite state integration enabling local temporal memory buffering.
- **Homeostatic Structural Plasticity & Pruning/Neurogenesis** (`mech_sonapse_homeostatic_plasticity`, confidence=`preliminary`): Hebbian error-modulated weight updates paired with firing-rate homeostatic scaling, magnitude pruning, and sparse regrowth.
- **SONAPSE-SCX Connectome State Exchange** (`mech_sonapse_scx_exchange`, confidence=`engineering_abstraction`): Portable, content-hashed connectome snapshot representation for lineage tracking and cross-lab replay.
- **Computational Imagination & Internal Rollout** (`mech_sonapse_imagination`, confidence=`exploratory`): Internal world-state rollout for predictive error minimisation and planning.
- **Neural & Axonal Grafting** (`mech_axonal_graft`, confidence=`preliminary`): Cross-network or cross-connectome grafting of neural sub-circuits.
- **Neuromodulatory Gating** (`mech_neuromodulation`, confidence=`preliminary`): Global/regional modulatory signals (dopamine/serotonin/ACh analogues) regulating plasticity.
- **STDP & Hebbian Plasticity** (`mech_stdp_hebbian`, confidence=`preliminary`): Spike-timing-dependent or Hebbian local synaptic weight adaptation.
- **Dual-Soma / Multi-Compartment Dendrites** (`mech_dual_soma_dendrite`, confidence=`preliminary`): Multi-compartment soma/dendrite integration for local temporal buffering.
- **Connectome Exchange (SCX)** (`mech_connectome_scx`, confidence=`preliminary`): Portable connectome serialisation and structural lineage exchange.
- **Computational Imagination & Rollout** (`mech_computational_imagination`, confidence=`preliminary`): Internal generative simulation / dream / oneiric rollout for planning.
- **Homeostatic Synaptic Scaling** (`mech_homeostatic_scaling`, confidence=`preliminary`): Activity-dependent gain/threshold regulation preventing runaway excitation or silence.
- **Structural Pruning & Neurogenesis** (`mech_structural_pruning`, confidence=`preliminary`): Dynamic synapse/neuron elimination and regrowth during development.
- **Neural Oscillations & Synchrony** (`mech_neural_oscillation`, confidence=`preliminary`): Rhythmic/spectral phase coupling and population synchronisation.
- **Metabolic / Energy Virtualisation** (`mech_metabolic_constraint`, confidence=`preliminary`): Energy-budgeted neural computation and metabolic homeostasis.
- **Developmental Morphogenesis** (`mech_morphogenesis`, confidence=`preliminary`): Self-organising developmental growth rules for neural topology.

## Experiment Evidence (with Provenance)
- `exp_sonapse_2026_8ab6fce5` [completed / controlled_experiment] arch=`sonapse_connectome_plasticity` seed=`2026` metrics={'prediction_error': 0.008588, 'memory_retention_score': 0.989343, 'connectome_stability': 0.957129, 'connection_density': 0.944149} src=`https://github.com/kai9987kai/SONAPSE-central`
- `exp_sonapse_137_1d90295f` [completed / controlled_experiment] arch=`sonapse_connectome_plasticity` seed=`137` metrics={'prediction_error': 0.009301, 'memory_retention_score': 0.991876, 'connectome_stability': 0.955507, 'connection_density': 0.943706} src=`https://github.com/kai9987kai/SONAPSE-central`
- `exp_sonapse_42_44b8f0cd` [completed / controlled_experiment] arch=`sonapse_connectome_plasticity` seed=`42` metrics={'prediction_error': 0.00934, 'memory_retention_score': 0.984544, 'connectome_stability': 0.968915, 'connection_density': 0.953901} src=`https://github.com/kai9987kai/SONAPSE-central`
- `html_NeuroPulse-CableLab_42` [completed / reproducible_experiment] arch=`NeuroPulse-CableLab` seed=`42` metrics={'has_research_bridge': 0.0, 'canvas_count': 15.0, 'svg_count': 0.0, 'console_errors': 0.0} src=`https://github.com/kai9987kai/NeuroPulse-CableLab`
- `orig_NexusBioTwin_42_1fc56f` [failed / negative_result] arch=`NexusBioTwin` seed=`42` metrics={} src=`https://github.com/kai9987kai/NexusBioTwin`
- `orig_NEUROWEAVE-N1_42_b3e073` [failed / negative_result] arch=`NEUROWEAVE-N1` seed=`42` metrics={} src=`https://github.com/kai9987kai/NEUROWEAVE-N1`
- `orig_NEURO-VIRTUAL_42_5f988f` [failed / negative_result] arch=`NEURO-VIRTUAL` seed=`42` metrics={} src=`https://github.com/kai9987kai/NEURO-VIRTUAL`
- `orig_morpheus_42_c99315` [failed / negative_result] arch=`morpheus` seed=`42` metrics={} src=`https://github.com/kai9987kai/morpheus`
- `orig_GenesisEngine_42_02bc64` [failed / negative_result] arch=`GenesisEngine` seed=`42` metrics={} src=`https://github.com/kai9987kai/GenesisEngine`
- `orig_SONAPSE-SCX_42_983e24` [failed / negative_result] arch=`SONAPSE-SCX` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-SCX`
- `orig_SONAPSE-RECURSION_42_12732c` [completed / reproducible_experiment] arch=`SONAPSE-RECURSION` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-RECURSION`
- `orig_SONAPSE-ORIGIN_42_e9f920` [failed / negative_result] arch=`SONAPSE-ORIGIN` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-ORIGIN`
- `orig_SONAPSE-ONEIRIS_42_1aeaa2` [failed / negative_result] arch=`SONAPSE-ONEIRIS` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-ONEIRIS`
- `orig_SONAPSE-MORPHOGENESIS_42_6801ae` [completed / reproducible_experiment] arch=`SONAPSE-MORPHOGENESIS` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-MORPHOGENESIS`
- `orig_Sonapse-LAB_42_50a106` [completed / reproducible_experiment] arch=`Sonapse-LAB` seed=`42` metrics={} src=`https://github.com/kai9987kai/Sonapse-LAB`
- `orig_sonapse-evo_42_334b72` [completed / reproducible_experiment] arch=`sonapse-evo` seed=`42` metrics={} src=`https://github.com/kai9987kai/sonapse-evo`
- `orig_SONAPSE-CONNECTOME_42_cfc04b` [failed / negative_result] arch=`SONAPSE-CONNECTOME` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-CONNECTOME`
- `exp_sonapse_42_2397f5ae` [completed / controlled_experiment] arch=`sonapse_connectome_plasticity` seed=`42` metrics={'prediction_error': 0.069057, 'memory_retention_score': 0.877245, 'connectome_stability': 0.980794, 'connection_density': 0.974734} src=`https://github.com/kai9987kai/SONAPSE-central`
- `hist_1f8b391940d8` [completed / raw_experimental_artifact] arch=`NeuroDSL-Infinity-Studio2` seed=`None` metrics={'total_experiments': 2.0} src=`https://github.com/kai9987kai/NeuroDSL-Infinity-Studio2`
- `hist_113f085c1029` [completed / raw_experimental_artifact] arch=`GhostInTheMachine` seed=`None` metrics={'seed': 17.0, 'nodes': 120.0, 'steps': 5000.0, 'elapsed_seconds': 9.625148515000092, 'diagnostic_interval': 50.0, 'perturb_interval': 500.0, 'first_event_step': 1600.0, 'ghost_events': 1.0, 'ghost_step_estimate': 3450.0, 'consolidation_events': 1.0, 'mean_ghost_index': 0.665713533700312, 'max_ghost_index': 0.7062108007919216, 'mean_convergence': 0.5546844279334594, 'max_convergence': 0.6220975936344886, 'mean_topology_balance': 0.40232018738035935, 'mean_functional_integration': 0.3647658652035693, 'mean_functional_segregation': 0.44980244248961776, 'mean_avalanche_criticality': 0.766126941589031, 'mean_branching_ratio': 0.8068637478873011, 'mean_counterfactual_agency': 0.8318581266609988, 'mean_multiscale_entropy': 0.9547900121902192, 'mean_mesocircuit_flow': 0.9316457308260077, 'mean_ei_balance': 0.9024723538328487, 'mean_geometry_score': 0.5347410901285976, 'final_recurrent_gain': 1.18} src=`https://github.com/kai9987kai/GhostInTheMachine`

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
- `hyp_sonapse_dual_soma_homeostasis`: Enabling dual-soma dendritic state integration alongside periodic synaptic pruning and homeostatic firing-rate scaling maintains connectome stability while improving associative recall. (supporting=['exp_sonapse_2026_8ab6fce5', 'exp_sonapse_137_1d90295f', 'exp_sonapse_42_44b8f0cd', 'html_NeuroPulse-CableLab_42', 'orig_SONAPSE-RECURSION_42_12732c'])