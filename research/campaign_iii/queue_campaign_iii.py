"""Queue the Campaign III follow-up studies on the existing persistent NEXUS worker.

Only registers manifests (status=queued); the running worker executes them sequentially under the
surface_pro limits (1 concurrent job, 8 h/day, 15 GB free-disk floor). No job is executed here.
Usage: python queue_campaign_iii.py SONAPSE_REV SUPERMIX_REV
"""
import json
import sys
import time
from pathlib import Path

from nexus_research.config import NexusConfig
from nexus_research.schemas import EvidenceQuality, ExperimentManifest, ExperimentStatus, Programme, RuntimeTier
from nexus_research.storage import NexusStore

SON_REV, SUP_REV = sys.argv[1], sys.argv[2]
ROOT = Path(r"C:\Users\kai99\Desktop\kjk")
OUT = ROOT / "data" / "reports" / "campaign_iii"
CACHE = ROOT / "data" / "cache" / "repos"
SON = ("https://github.com/kai9987kai/SONAPSE-central", Programme.SONAPSE, SON_REV)
SUP = ("https://github.com/kai9987kai/SUPERMIX-central", Programme.SUPERMIX, SUP_REV)

JOBS = []


def job(eid, repo, script, args, seed, protocol, hypothesis, arch, baseline, timeout):
    JOBS.append(dict(eid=eid, repo=repo, script=script, args=args, seed=seed, protocol=protocol,
                     hypothesis=hypothesis, arch=arch, baseline=baseline, timeout=timeout))


for s in range(90001, 90009):
    job(f"c3_protect_{s}", SON, "research/campaign_iii/protection_families.py",
        ["--seed", str(s), "--output", str(OUT / "protection" / f"c3_protect_{s}.json")], s, "c3_protection_task_families",
        "Cumulative importance-based edge protection lowers mean old-task MSE vs an equal-count random mask on 4 independent "
        "task families x 8 tasks; compared with EWC at two prespecified strengths. Primary: importance minus random mean_old_mse.",
        "plastic_recurrent_subgraph_protection", "random_mask_equal_count", 300)
for s in range(85001, 85013):
    job(f"c3_specialise_{s}", SUP, "research/campaign_iii/expert_specialisation.py",
        ["--seed", str(s), "--output", str(OUT / "specialisation" / f"c3_specialise_{s}.json")], s, "c3_expert_specialisation_no_markers",
        "Learned routing (soft gate / k-means) recovers specialisation without privileged domain markers. Primary: unseen-generator "
        "accuracy with markers removed, learned_gate minus dense replay; diagnostic route/domain NMI.",
        "hard_and_learned_routing_vs_dense", "dense_replay", 400)
for s in range(86001, 86009):
    job(f"c3_oneiris_{s}", SON, "research/campaign_iii/oneiris_continuation.py",
        ["--seed", str(s), "--oneiris", str(CACHE / "SONAPSE-ONEIRIS"), "--output", str(OUT / "oneiris" / f"c3_oneiris_{s}.json")], s,
        "c3_oneiris_independent_continuation",
        "Native resume reproduces uninterrupted training bit-exactly (model and Adam hashes) at 180/300/600 actual updates and "
        "additional updates reduce held-out prediction error on unseen test sequences; hashes differ across seeds.",
        "SONAPSE-ONEIRIS@9416755", "uninterrupted_training", 900)
for i, sc in enumerate((1.0, 2.0, 3.0, 4.0)):
    job(f"c3_poseidon_s{int(sc)}", SUP, "research/campaign_iii/poseidon_stress.py",
        ["--poseidon", str(CACHE / "Supermix-Poseidon"), "--scarcity", str(sc), "--worlds", "32",
         "--output", str(OUT / "poseidon" / f"c3_poseidon_s{int(sc)}.json")], 870000001, "c3_poseidon_scarcity_stress",
        f"AURA and CHIMERA do not improve survival over the frozen Tidal core (sha a053104a) at scarcity {sc}; 32 new paired worlds.",
        "Supermix-Poseidon@b92654e AURA/CHIMERA", "frozen_core_policy", 900)
for k, seeds in enumerate(("88001,88002,88003,88004", "88005,88006,88007,88008")):
    job(f"c3_tether_{k + 1}", SUP, "research/campaign_iii/tether_correlated.py",
        ["--tether", str(CACHE / "Supermix-Tether"), "--seeds", seeds, "--output", str(OUT / "tether" / f"c3_tether_{k + 1}.json")],
        int(seeds.split(",")[0]), "c3_tether_correlated_failure",
        "Tether beats IIT under correlated double specialist failure on a new digit partition (data_seed 2718). "
        "Primary: tether minus iit damage_two_soft accuracy; secondary damage_two_correlated, damage_two, damage_common.", "Supermix-Tether@5edc921", "iit", 3000)
for s in range(89001, 89009):
    job(f"c3_genesis_{s}", SON, "research/campaign_iii/genesis_adaptation.py",
        ["--genesis", str(CACHE / "GenesisEngine"), "--seed", str(s), "--output", str(OUT / "genesis" / f"c3_genesis_{s}.json")], s,
        "c3_genesis_unseen_world_adaptation",
        "Reward-modulated plasticity yields higher frozen held-out foraging than genetic-only and shuffled-reward populations "
        "from identical 36-organism starts and tick budgets.", "GenesisEngine@a43099e", "genetic_only_and_shuffled_reward", 1800)
job("c3_repair_symbiosis_pilot", SON, "research/campaign_iii/native_protocol.py",
    ["--repo", str(CACHE / "SONAPSE-SYMBIOSIS"), "--pin", "973c541d8349d719298033cda248cb954c4fea32", "--script", "scripts/run_pilot.py",
     "--results", "results", "--timeout", "2400", "--output", str(OUT / "repair" / "symbiosis_pilot.json")], 11,
    "c3_native_protocol_repair", "Native SYMBIOSIS two-seed pilot (11, 29) without the help probe, fresh outputs, per-arm rows preserved.",
    "SONAPSE-SYMBIOSIS@973c541", "historical_pilot_same_revision", 2700)
job("c3_repair_spectra_pilot", SON, "research/campaign_iii/native_protocol.py",
    ["--repo", str(CACHE / "SONAPSE-SPECTRA"), "--pin", "e8ff99a7609a09672b93a8bbe21266356b53cb35", "--script", "scripts/run_pilot.py",
     "--results", "results", "--timeout", "2400", "--output", str(OUT / "repair" / "spectra_pilot.json"), "--", "--offline", "--no-resume"], 101,
    "c3_native_protocol_repair", "Native SPECTRA pilot (seeds 101, 202) --offline --no-resume, fresh outputs, per-arm rows preserved.",
    "SONAPSE-SPECTRA@e8ff99a", "historical_pilot_same_revision", 2700)
job("c3_repair_spectra_primary", SON, "research/campaign_iii/native_protocol.py",
    ["--repo", str(CACHE / "SONAPSE-SPECTRA"), "--pin", "e8ff99a7609a09672b93a8bbe21266356b53cb35", "--script", "scripts/run_primary.py",
     "--results", "results", "--timeout", "3300", "--output", str(OUT / "repair" / "spectra_primary.json"), "--", "--offline", "--no-resume"], 101,
    "c3_native_protocol_repair", "Native SPECTRA five-seed primary (101-505) --offline --no-resume after the pilot; completeness vs frozen manifest.",
    "SONAPSE-SPECTRA@e8ff99a", "historical_primary_same_revision", 3600)

if __name__ == "__main__":
    cfg = NexusConfig.load()
    store = NexusStore(cfg)
    existing = {e.experiment_id for e in store.list_experiments()}
    queued = []
    for j in JOBS:
        if j["eid"] in existing:
            continue
        url, prog, rev = j["repo"]
        store.upsert_experiment(ExperimentManifest(
            experiment_id=j["eid"], project_id=f"github:kai9987kai/{url.rsplit('/', 1)[1]}", programme=prog, repository_url=url,
            git_revision=rev, adapter_version="0.1.0", protocol=j["protocol"], hypothesis=j["hypothesis"],
            architecture_identity=j["arch"], dataset_identity="see script docstring; train/test from disjoint seeds",
            baseline_identity=j["baseline"], random_seed=j["seed"], status=ExperimentStatus.QUEUED, runtime_tier=RuntimeTier.PILOT,
            evidence_quality=EvidenceQuality.CONTROLLED_EXPERIMENT,
            training_config={"seed": j["seed"], "adapter": "original_repo_python", "repository_url": url, "entrypoint": j["script"],
                             "skip_help_probe": True, "cli_args": j["args"], "timeout_sec": j["timeout"], "campaign": "III"}))
        queued.append(j["eid"])
        time.sleep(0.01)  # strictly increasing timestamps -> worker runs jobs in this order
    print(json.dumps({"queued": queued, "count": len(queued)}, indent=1))
