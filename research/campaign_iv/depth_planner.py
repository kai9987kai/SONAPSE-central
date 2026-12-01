"""Campaign V: turn every missing depth criterion into an evidence-linked completion, a planned investigation, or a
justified inapplicable disposition. Writes data/reports/campaign_v/REPOSITORY_SCIENTIFIC_DEPTH.{json,csv}, and
data/registry/depth_dispositions.json (consumed by work_registry.py).

Repository class (from source audit + native counters; listed explicitly below, not inferred from names):
  trainable  : learnable parameters/genomes updated by the repository's own procedure
  simulation : dynamics without learning (browser labs, simulators); 'extended' = longer horizon, 'longitudinal' =
               trajectory over horizon, 'stopping' = stationarity rule
  tool       : formats, infrastructure, meta/central repositories, deterministic tools -> training-type criteria inapplicable
One planned investigation per repository covers all of its applicable gaps (no duplicate jobs).
"""
import csv, json, sqlite3
from pathlib import Path

ROOT = Path(r"C:\Users\kai99\Desktop\kjk")
TOOL = {"SONAPSE-central": "meta repository (aggregates other repos' runs)", "SUPERMIX-central": "meta repository",
        "SONAPSE-SCX": "checkpoint file-format library (no learning or dynamics)", "FIELDLEDGER": "COBOL/HTML ledger tool (deterministic)",
        "Envo-agent-os": "x86 hobby operating system (deterministic)", "FAULTLINE": "deterministic panel-selection algorithm (no training); depth comes via Tether combination studies",
        "CIFAR-100": "evaluation of one committed checkpoint; training pipeline mislabelled (CIFAR-10) and teacher head untrained",
        "Causeway": "causal-query browser tool (deterministic)"}
SIM = {"CausalTrace-Lab", "DIAMOND-SIM", "Ecosim-Hivemind", "FLY-DIAMOND-NEXUS", "HYPERION-20", "MEMORY-CARRIER-OBSERVATORY", "MOLT",
       "Mnemorph", "NEUROWEAVE-LAB", "ODDITY-LAB", "SONAPSE-FRACTAL", "TESSERA", "didactic-lamp", "EcoSim", "Two-Soma-Neuron-Lab"}
STOP_TRAIN = ("stop when the held-out primary metric improves < 1 % (relative) over two consecutive checkpoints, or on "
              "a regression of > 2 % sustained over two checkpoints, or at the authorised budget; report the stopping step")
STOP_SIM = "stop extending the horizon when every primary readout changes < 1 % between successive doublings (stationarity) or diverges (instability)"
LINKS = {  # completed or queued Campaign IV/V work that addresses specific criteria
    "SONAPSE-ONEIRIS": {"extended_training": "c4 oneiris_long 600->2400 (5 seeds)", "longitudinal": "c4 oneiris_long", "stopping_criterion": "c4: plateau after 1200 updates",
                        "baseline": "c4 fresh-training matched-budget control", "heldout": "c4 held-out test-partition sequences"},
    "Supermix-Tether": {"baseline": "c4 tether_faultline IIT + ensembles", "stopping_criterion": "native: min validation CE checkpoint selection"},
    "SONAPSE-RECURSION": {"baseline": "queued c5_recursion_panel (linear, hold, AR(2), scheduled)", "heldout": "queued c5_recursion_panel (independent test drive)"},
    "Supermix": {"independent_replication": "c4 lineage panels 4242 + 5151", "heldout": "queued c5_unseen_* (frozen Level A-E)", "extended_training": "queued c4_fact_* factorial arms"},
    "SUPERMIX-ANTIPODE": {"independent_replication": "c4_rep_SUPERMIX-ANTIPODE (5 new seeds; replicated)"},
    "QuantumBot": {"independent_replication": "c4_rep_QuantumBot (seeds 5-11; replicated null)"},
    "CORTEX-ECCNR": {"independent_replication": "c4_rep_CORTEX-ECCNR (5 new replicates; replicated null)"},
    "Two-Soma-Neuron-Lab": {"independent_replication": "c4_rep_Two-Soma-Neuron-Lab (20 new seeds; stronger negative)"},
    "didactic-lamp": {"independent_replication": "c4_rep_didactic-lamp (10 new seeds)"},
}


def main():
    depth = json.loads((ROOT / "data/reports/campaign_iv/DEPTH_ASSESSMENT.json").read_text())
    cfg = json.loads((ROOT / "data/workspaces/c4_single_run_configs.json").read_text())
    rows, disp = [], {}
    for r in depth:
        repo = r["repository"]
        cls = "tool" if repo in TOOL else "simulation" if repo in SIM else "trainable"
        entry = cfg.get(repo, [[None, None, None, None]])[0][3] if repo in cfg else "Campaign III genuine-run entrypoint (see experiment table)"
        plan = dict(question=f"Does {repo}'s claimed mechanism hold on independent seeds, held-out conditions and longer exposure against its own control arm?",
                    native_protocol=entry, baseline="the repository's own control arm; if none, the simplest conventional alternative (linear / random / no-mechanism ablation)",
                    seed_panel="8 seeds disjoint from every prior panel (where the native protocol is seeded)",
                    budget="<= 2 h per stage, staged x1 -> x4 -> x16 exposure, within the portfolio 4 h/day share",
                    evaluation="held-out split / unseen seeds or worlds; paired bootstrap CI + sign test; Holm across secondaries",
                    telemetry="native counters, learning/trajectory curve at each stage, wall time, checkpoint hashes",
                    stopping=STOP_SIM if cls == "simulation" else STOP_TRAIN,
                    archival="receipt + raw outputs via explicit allowlist to the programme evidence bank; hash-verified")
        for m in r["missing"]:
            link = LINKS.get(repo, {}).get(m)
            if link:
                state, why = ("completed" if link.startswith("c4") and "queued" not in link else "queued"), link
            elif cls == "tool" and m in ("extended_training", "longitudinal", "stopping_criterion", "independent_replication", "heldout"):
                state, why = "inapplicable", TOOL[repo] + (" ; deterministic reproduction is the applicable check" if m == "independent_replication" else "")
            elif cls == "simulation" and m in ("extended_training", "longitudinal"):
                state, why = "protocol_designed", "simulation: longer horizon (x4, x16) with trajectory readouts replaces training exposure"
            else:
                state, why = "protocol_designed", "covered by the repository's single planned investigation"
            rows.append(dict(repository=repo, repo_class=cls, criterion=m, state=state, rationale_or_evidence=why, **({} if state == "inapplicable" else plan)))
            disp[f"depth_{repo}_{m}"] = dict(state=state, next_action=why)
    out = ROOT / "data/reports/campaign_v"; out.mkdir(parents=True, exist_ok=True)
    (out / "REPOSITORY_SCIENTIFIC_DEPTH.json").write_text(json.dumps(rows, indent=1))
    with open(out / "REPOSITORY_SCIENTIFIC_DEPTH.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=sorted({k for x in rows for k in x})); w.writeheader(); w.writerows(rows)
    (ROOT / "data/registry/depth_dispositions.json").write_text(json.dumps(disp, indent=1))
    from collections import Counter
    print(len(rows), "gaps;", Counter(x["state"] for x in rows), Counter(x["repo_class"] for x in rows))


if __name__ == "__main__":
    main()
