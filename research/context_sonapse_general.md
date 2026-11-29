# NEXUS Research Context Package (`sonapse_general`)
Generated: `2026-11-29T10:32:43.324742+00:00` | Target: `sonapse`

## Executive Summary
- Projects: 52 | Experiments: 757 (Failed: 29) | Failure Diagnostics: 45 | Mechanisms: 11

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
- `c2_ver_Sonapse-LAB_42_973fd` [completed / controlled_experiment] arch=`Sonapse-LAB` seed=`42` metrics={} src=`https://github.com/kai9987kai/Sonapse-LAB`
- `c2_ver_SONAPSE-SPECTRA_101_fcd44` [completed / controlled_experiment] arch=`SONAPSE-SPECTRA` seed=`101` metrics={} src=`https://github.com/kai9987kai/SONAPSE-SPECTRA`
- `c2_ver_SONAPSE-SYMBIOSIS_42_aec26` [completed / controlled_experiment] arch=`SONAPSE-SYMBIOSIS` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-SYMBIOSIS`
- `c2_orig_Sonapse-LAB_42_051ba` [failed / negative_result] arch=`Sonapse-LAB` seed=`42` metrics={} src=`https://github.com/kai9987kai/Sonapse-LAB`
- `c2_orig_sonapse-evo_42_bc3e7` [failed / negative_result] arch=`sonapse-evo` seed=`42` metrics={} src=`https://github.com/kai9987kai/sonapse-evo`
- `c2_orig_CORTEX-ECCNR_42_ef9dc` [failed / negative_result] arch=`CORTEX-ECCNR` seed=`42` metrics={} src=`https://github.com/kai9987kai/CORTEX-ECCNR`
- `c2_orig_SONAPSE-RECURSION_42_1dd44` [completed / controlled_experiment] arch=`SONAPSE-RECURSION` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-RECURSION`
- `c2_orig_SONAPSE-SPECTRA_101_6fde9` [failed / controlled_experiment] arch=`SONAPSE-SPECTRA` seed=`101` metrics={} src=`https://github.com/kai9987kai/SONAPSE-SPECTRA`
- `c2_orig_SONAPSE-SYMBIOSIS_42_df9f2` [failed / controlled_experiment] arch=`SONAPSE-SYMBIOSIS` seed=`42` metrics={} src=`https://github.com/kai9987kai/SONAPSE-SYMBIOSIS`
- `c2_verify_ONEIRIS_seed303_a7fff` [completed / controlled_experiment] arch=`SONAPSE-ONEIRIS` seed=`303` metrics={'step': 180.0, 'loss': 0.031448788940906525, 'grad_norm': 0.056748177856206894, 'spatial': 0.015289202332496643, 'pixel': 0.06141379848122597, 'value': 0.12762756645679474} src=`https://github.com/kai9987kai/SONAPSE-ONEIRIS`
- `c2_verify_ONEIRIS_seed202_cfc3e` [completed / controlled_experiment] arch=`SONAPSE-ONEIRIS` seed=`202` metrics={'step': 180.0, 'loss': 0.02866809442639351, 'grad_norm': 0.0707971453666687, 'spatial': 0.014859260991215706, 'pixel': 0.05729411169886589, 'value': 0.08739730715751648} src=`https://github.com/kai9987kai/SONAPSE-ONEIRIS`
- `c2_verify_ONEIRIS_seed101_568df` [completed / controlled_experiment] arch=`SONAPSE-ONEIRIS` seed=`101` metrics={'step': 180.0, 'loss': 0.027716442942619324, 'grad_norm': 0.06889153271913528, 'spatial': 0.013040533289313316, 'pixel': 0.059355538338422775, 'value': 0.0997978076338768} src=`https://github.com/kai9987kai/SONAPSE-ONEIRIS`
- `c2_sonapse_10_repair_combined_consolidated_sonapse_4096` [completed / controlled_experiment] arch=`10_repair_combined_consolidated_sonapse` seed=`4096` metrics={'phase1_confirmatory_retention': 0.8796, 'phase4_plasticity_retention': 0.999592, 'harmonic_memory_plasticity_score': 0.935765, 'heldout_noisy_prediction_error': 0.081661, 'connection_density': 0.71379} src=`https://github.com/kai9987kai/SONAPSE-central`
- `c2_sonapse_10_repair_combined_consolidated_sonapse_2026` [completed / controlled_experiment] arch=`10_repair_combined_consolidated_sonapse` seed=`2026` metrics={'phase1_confirmatory_retention': 0.703355, 'phase4_plasticity_retention': 0.999599, 'harmonic_memory_plasticity_score': 0.82571, 'heldout_noisy_prediction_error': 0.167167, 'connection_density': 0.638889} src=`https://github.com/kai9987kai/SONAPSE-central`
- `c2_sonapse_10_repair_combined_consolidated_sonapse_1729` [completed / controlled_experiment] arch=`10_repair_combined_consolidated_sonapse` seed=`1729` metrics={'phase1_confirmatory_retention': 0.569899, 'phase4_plasticity_retention': 0.999805, 'harmonic_memory_plasticity_score': 0.725981, 'heldout_noisy_prediction_error': 0.304956, 'connection_density': 0.665179} src=`https://github.com/kai9987kai/SONAPSE-central`
- `c2_sonapse_10_repair_combined_consolidated_sonapse_1024` [completed / controlled_experiment] arch=`10_repair_combined_consolidated_sonapse` seed=`1024` metrics={'phase1_confirmatory_retention': 0.827452, 'phase4_plasticity_retention': 0.999744, 'harmonic_memory_plasticity_score': 0.905475, 'heldout_noisy_prediction_error': 0.103229, 'connection_density': 0.68378} src=`https://github.com/kai9987kai/SONAPSE-central`
- `c2_sonapse_10_repair_combined_consolidated_sonapse_512` [completed / controlled_experiment] arch=`10_repair_combined_consolidated_sonapse` seed=`512` metrics={'phase1_confirmatory_retention': 0.68218, 'phase4_plasticity_retention': 0.999866, 'harmonic_memory_plasticity_score': 0.811023, 'heldout_noisy_prediction_error': 0.195574, 'connection_density': 0.641617} src=`https://github.com/kai9987kai/SONAPSE-central`
- `c2_sonapse_10_repair_combined_consolidated_sonapse_256` [completed / controlled_experiment] arch=`10_repair_combined_consolidated_sonapse` seed=`256` metrics={'phase1_confirmatory_retention': 0.778085, 'phase4_plasticity_retention': 0.999799, 'harmonic_memory_plasticity_score': 0.875117, 'heldout_noisy_prediction_error': 0.160794, 'connection_density': 0.679563} src=`https://github.com/kai9987kai/SONAPSE-central`
- `c2_sonapse_10_repair_combined_consolidated_sonapse_137` [completed / controlled_experiment] arch=`10_repair_combined_consolidated_sonapse` seed=`137` metrics={'phase1_confirmatory_retention': 0.839234, 'phase4_plasticity_retention': 0.999886, 'harmonic_memory_plasticity_score': 0.912543, 'heldout_noisy_prediction_error': 0.105628, 'connection_density': 0.703373} src=`https://github.com/kai9987kai/SONAPSE-central`
- `c2_sonapse_10_repair_combined_consolidated_sonapse_42` [completed / controlled_experiment] arch=`10_repair_combined_consolidated_sonapse` seed=`42` metrics={'phase1_confirmatory_retention': 0.896945, 'phase4_plasticity_retention': 0.999529, 'harmonic_memory_plasticity_score': 0.945462, 'heldout_noisy_prediction_error': 0.042604, 'connection_density': 0.591022} src=`https://github.com/kai9987kai/SONAPSE-central`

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
- `hyp_c2_sonapse_engram_protection_local_homeo`: Global multiplicative homeostatic matrix rescaling (not magnitude pruning) causes the -18.9 pp Phase-1 recall drop under 4-phase interference. Locking top-15% high-importance Phase-1 edges while retaining 20% structural pruning achieves 0.8806±0.1031 retention (Hedges' g=+1.90, BH-FDR q=0.0040 vs naive SONAPSE; +8.62 pp over fixed baseline). (supporting=['c2_sonapse_08_repair_memory_protected_subgraph_42', 'c2_sonapse_08_repair_memory_protected_subgraph_137', 'c2_sonapse_08_repair_memory_protected_subgraph_256', 'c2_sonapse_08_repair_memory_protected_subgraph_512', 'c2_sonapse_08_repair_memory_protected_subgraph_1024'])