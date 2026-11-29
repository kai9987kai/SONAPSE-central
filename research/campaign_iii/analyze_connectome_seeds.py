"""Seed-robustness of every SONAPSE-CONNECTOME preregistered comparison across the archived seed (42) and five new seeds."""
import glob, json, os, sys
root = sys.argv[1]
seeds = [42, 101, 202, 303, 404, 505]
rows = {}
for sd in seeds:
    for f in glob.glob(os.path.join(root, f"connectome_s{sd}_repo", "experiments", "c3", f"EXP_*_seed{sd}.json")):
        d = json.load(open(f, encoding="utf-8"))
        for comp, st in (d.get("statistical_analysis") or {}).items():
            if isinstance(st, dict) and "diff" in st:
                rows.setdefault((d["experiment_id"], d["title"], comp), {})[sd] = (st["diff"], st.get("p_value"))
out = []
for (eid, title, comp), by in sorted(rows.items()):
    diffs = [by[s][0] for s in seeds if s in by]
    ps = [by[s][1] for s in seeds if s in by and by[s][1] is not None]
    same = all(x > 0 for x in diffs) or all(x < 0 for x in diffs)
    sig = sum(p < 0.05 for p in ps)
    seed42_sig = 42 in by and by[42][1] is not None and by[42][1] < 0.05
    verdict = ("robust" if same and sig >= 5 else "consistent_direction_not_significant" if same and sig < 5
               else "seed_dependent")
    out.append(dict(experiment=eid, title=title, comparison=comp, n_seeds=len(diffs), same_sign=same, n_significant=sig,
                    archived_seed42_significant=seed42_sig, verdict=verdict, per_seed={str(s): by[s] for s in by}))
json.dump(out, open(os.path.join(root, "connectome_seed_robustness.json"), "w"), indent=1)
from collections import Counter
print(Counter(o["verdict"] for o in out))
print("archived seed-42 significant claims:", sum(o["archived_seed42_significant"] for o in out),
      "of which robust:", sum(o["archived_seed42_significant"] and o["verdict"] == "robust" for o in out))
for o in out:
    if o["archived_seed42_significant"] or o["verdict"] == "robust":
        print(f"{o['experiment']} {o['comparison'][:48]:48s} sig {o['n_significant']}/{o['n_seeds']} same_sign {o['same_sign']} -> {o['verdict']}")
