# NEXUS Research Context Package (`sonapse_general`)
Generated: `2026-11-28T22:39:32.892393+00:00` | Target: `sonapse`

## Executive Summary
- Projects: 52 | Experiments: 665 (Failed: 24) | Failure Diagnostics: 40 | Mechanisms: 11

## Key Mechanisms
- **Dual-Soma / Multi-Compartment Dendrites** (`mech_dual_soma_dendrite`, confidence=`preliminary`): Multi-compartment soma/dendrite integration for local temporal buffering.
- **Neuromodulatory Gating** (`mech_neuromodulation`, confidence=`preliminary`): Global/regional modulatory signals (dopamine/serotonin/ACh analogues) regulating plasticity.
- **Connectome Exchange (SCX)** (`mech_connectome_scx`, confidence=`preliminary`): Portable connectome serialisation and structural lineage exchange.
- **Developmental Morphogenesis** (`mech_morphogenesis`, confidence=`preliminary`): Self-organising developmental growth rules for neural topology.
- **Structural Pruning & Neurogenesis** (`mech_structural_pruning`, confidence=`preliminary`): Dynamic synapse/neuron elimination and regrowth during development.
- **Neural & Axonal Grafting** (`mech_axonal_graft`, confidence=`preliminary`): Cross-network or cross-connectome grafting of neural sub-circuits.
- **Computational Imagination & Rollout** (`mech_computational_imagination`, confidence=`preliminary`): Internal generative simulation / dream / oneiric rollout for planning.
- **Homeostatic Synaptic Scaling** (`mech_homeostatic_scaling`, confidence=`preliminary`): Activity-dependent gain/threshold regulation preventing runaway excitation or silence.
- **STDP & Hebbian Plasticity** (`mech_stdp_hebbian`, confidence=`preliminary`): Spike-timing-dependent or Hebbian local synaptic weight adaptation.
- **Neural Oscillations & Synchrony** (`mech_neural_oscillation`, confidence=`preliminary`): Rhythmic/spectral phase coupling and population synchronisation.
- **Metabolic / Energy Virtualisation** (`mech_metabolic_constraint`, confidence=`preliminary`): Energy-budgeted neural computation and metabolic homeostasis.

## Experiment Evidence (with Provenance)
- `long_SONAPSE-ORIGIN_137_f57e7c` [queued / controlled_experiment] arch=`SONAPSE-ORIGIN` seed=`137` metrics={} src=`https://github.com/kai9987kai/SONAPSE-ORIGIN`
- `long_NEUROWEAVE-N1_256_b7eb36` [queued / controlled_experiment] arch=`NEUROWEAVE-N1` seed=`256` metrics={} src=`https://github.com/kai9987kai/NEUROWEAVE-N1`
- `long_NEUROWEAVE-N1_137_96a500` [queued / controlled_experiment] arch=`NEUROWEAVE-N1` seed=`137` metrics={} src=`https://github.com/kai9987kai/NEUROWEAVE-N1`
- `long_SONAPSE-ONEIRIS_256_3796e8` [queued / controlled_experiment] arch=`SONAPSE-ONEIRIS` seed=`256` metrics={} src=`https://github.com/kai9987kai/SONAPSE-ONEIRIS`
- `long_SONAPSE-ONEIRIS_137_dbb01e` [queued / controlled_experiment] arch=`SONAPSE-ONEIRIS` seed=`137` metrics={} src=`https://github.com/kai9987kai/SONAPSE-ONEIRIS`
- `long_SONAPSE-CONNECTOME_256_0d6bb9` [queued / controlled_experiment] arch=`SONAPSE-CONNECTOME` seed=`256` metrics={} src=`https://github.com/kai9987kai/SONAPSE-CONNECTOME`
- `long_SONAPSE-CONNECTOME_137_775777` [queued / controlled_experiment] arch=`SONAPSE-CONNECTOME` seed=`137` metrics={} src=`https://github.com/kai9987kai/SONAPSE-CONNECTOME`
- `long_GenesisEngine_512_59f670` [queued / controlled_experiment] arch=`GenesisEngine` seed=`512` metrics={} src=`https://github.com/kai9987kai/GenesisEngine`
- `long_GenesisEngine_256_2c29a4` [queued / controlled_experiment] arch=`GenesisEngine` seed=`256` metrics={} src=`https://github.com/kai9987kai/GenesisEngine`
- `sci3_NEURO-VIRTUAL_42_54cc51` [completed / controlled_experiment] arch=`NEURO-VIRTUAL` seed=`42` metrics={'provenance.nodes': 238.0, 'provenance.directedEdges': 4851.0, 'provenance.summedWeight': 20847.0, 'provenance.rawFiles.bytes': 1120.0} src=`https://github.com/kai9987kai/NEURO-VIRTUAL`
- `sci3_SONAPSE-MORPHOGENESIS_42_24e4d2` [failed / negative_result] arch=`SONAPSE-MORPHOGENESIS` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-MORPHOGENESIS`
- `sci2_SONAPSE-MORPHOGENESIS_7_26e5ae` [failed / negative_result] arch=`SONAPSE-MORPHOGENESIS` seed=`7` metrics={} src=`https://github.com/kai9987kai/SONAPSE-MORPHOGENESIS`
- `sci2_NEURO-VIRTUAL_42_f5458d` [failed / negative_result] arch=`NEURO-VIRTUAL` seed=`42` metrics={'provenance.nodes': 238.0, 'provenance.directedEdges': 4851.0, 'provenance.summedWeight': 20847.0, 'provenance.rawFiles.bytes': 1120.0} src=`https://github.com/kai9987kai/NEURO-VIRTUAL`
- `ablate_sonapse_full_sonapse_dual_soma_homeostatic_2026` [completed / controlled_experiment] arch=`full_sonapse_dual_soma_homeostatic` seed=`2026` metrics={'phase1_retention_score': 0.993996, 'heldout_noisy_prediction_error': 0.006691, 'connection_density': 0.829365} src=`https://github.com/kai9987kai/SONAPSE-central`
- `ablate_sonapse_full_sonapse_dual_soma_homeostatic_512` [completed / controlled_experiment] arch=`full_sonapse_dual_soma_homeostatic` seed=`512` metrics={'phase1_retention_score': 0.997273, 'heldout_noisy_prediction_error': 0.003645, 'connection_density': 0.830853} src=`https://github.com/kai9987kai/SONAPSE-central`
- `ablate_sonapse_full_sonapse_dual_soma_homeostatic_256` [completed / controlled_experiment] arch=`full_sonapse_dual_soma_homeostatic` seed=`256` metrics={'phase1_retention_score': 0.986985, 'heldout_noisy_prediction_error': 0.013437, 'connection_density': 0.783482} src=`https://github.com/kai9987kai/SONAPSE-central`
- `ablate_sonapse_full_sonapse_dual_soma_homeostatic_137` [completed / controlled_experiment] arch=`full_sonapse_dual_soma_homeostatic` seed=`137` metrics={'phase1_retention_score': 0.987569, 'heldout_noisy_prediction_error': 0.012034, 'connection_density': 0.821925} src=`https://github.com/kai9987kai/SONAPSE-central`
- `ablate_sonapse_full_sonapse_dual_soma_homeostatic_42` [completed / controlled_experiment] arch=`full_sonapse_dual_soma_homeostatic` seed=`42` metrics={'phase1_retention_score': 0.980852, 'heldout_noisy_prediction_error': 0.015169, 'connection_density': 0.843998} src=`https://github.com/kai9987kai/SONAPSE-central`
- `ablate_sonapse_dual_soma_fixed_topology_2026` [completed / controlled_experiment] arch=`dual_soma_fixed_topology` seed=`2026` metrics={'phase1_retention_score': 0.998908, 'heldout_noisy_prediction_error': 0.001258, 'connection_density': 1.0} src=`https://github.com/kai9987kai/SONAPSE-central`
- `ablate_sonapse_dual_soma_fixed_topology_512` [completed / controlled_experiment] arch=`dual_soma_fixed_topology` seed=`512` metrics={'phase1_retention_score': 0.999037, 'heldout_noisy_prediction_error': 0.001248, 'connection_density': 1.0} src=`https://github.com/kai9987kai/SONAPSE-central`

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