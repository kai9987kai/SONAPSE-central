"""Prespecified paired contrasts for Campaign III (seed-paired mean difference, 95% percentile bootstrap, 10k resamples,
bootstrap seed 7). Reads raw per-seed outputs; writes effects.json. Primary endpoints are flagged."""
import json
import random
import statistics as st
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])


def boot(d, n=10000, seed=7):
    rng = random.Random(seed)
    if len(d) < 2:
        return [None, None]
    m = sorted(st.fmean(rng.choices(d, k=len(d))) for _ in range(n))
    return [m[int(0.025 * (n - 1))], m[int(0.975 * (n - 1))]]


def contrast(name, pairs, primary=False, lower_is_better=False):
    d = [b - a for a, b in pairs]
    ci = boot(d)
    better = None
    if ci[0] is not None:
        if ci[0] > 0:
            better = "treatment_higher"
        elif ci[1] < 0:
            better = "treatment_lower"
        else:
            better = "interval_includes_zero"
    return dict(contrast=name, primary=primary, n=len(d), mean_difference=st.fmean(d) if d else None, ci95=ci,
                direction=better, lower_is_better=lower_is_better,
                control_mean=st.fmean(a for a, _ in pairs) if pairs else None,
                treatment_mean=st.fmean(b for _, b in pairs) if pairs else None, differences=d)


def load(sub):
    return [json.loads(p.read_text()) for p in sorted((ROOT / sub).glob("c3_*.json"))]


out = {}
# M1 protection
rows = [r for f in load("protection") for r in f]
m1 = []
for fam in ("roll", "perm", "xor", "proj", "all"):
    sel = [r for r in rows if fam == "all" or r["family"] == fam]
    by = {}
    for r in sel:
        by.setdefault((r["seed"], r["family"]), {})[r["arm"]] = r
    for metric in ("mean_old_mse", "last_mse", "mean_forgetting"):
        for ctrl, trt in (("random", "importance"), ("unlocked", "importance"), ("ewc_4", "importance"), ("ewc_40", "importance")):
            if fam == "all":  # average families within seed so seeds stay the unit of replication
                seeds = sorted({s for s, _ in by})
                pairs = [(st.fmean(by[(s, f)][ctrl][metric] for f in ("roll", "perm", "xor", "proj") if (s, f) in by),
                          st.fmean(by[(s, f)][trt][metric] for f in ("roll", "perm", "xor", "proj") if (s, f) in by)) for s in seeds]
            else:
                pairs = [(v[ctrl][metric], v[trt][metric]) for v in by.values() if ctrl in v and trt in v]
            if pairs:
                m1.append(contrast(f"{fam}: {trt} minus {ctrl} {metric}", pairs,
                                   primary=(fam == "all" and ctrl == "random" and metric == "mean_old_mse"), lower_is_better=True))
out["M1_protection"] = m1

# S1 specialisation
rows = [r for f in load("specialisation") for r in f]
s1 = []
for markers in ("intact", "removed"):
    by = {}
    for r in rows:
        if r["markers"] == markers:
            by.setdefault(r["seed"], {})[r["arm"]] = r
    for split in ("test", "unseen"):
        for trt in ("true_proto", "kmeans", "learned_gate"):
            pairs = [(v["dense"]["outcomes"][split]["accuracy"], v[trt]["outcomes"][split]["accuracy"]) for v in by.values()]
            if pairs:
                s1.append(contrast(f"markers {markers}, {split}: {trt} minus dense accuracy", pairs,
                                   primary=(markers == "removed" and split == "unseen" and trt == "learned_gate")))
    for arm in ("true_proto", "kmeans", "learned_gate"):
        v = [r["outcomes"]["unseen"]["route_domain_nmi"] for r in rows if r["markers"] == markers and r["arm"] == arm]
        if v:
            s1.append(dict(contrast=f"markers {markers}: {arm} route/domain NMI (unseen)", n=len(v), mean=st.fmean(v), ci95=boot(v)))
out["S1_specialisation"] = s1

# O1 ONEIRIS
files = load("oneiris")
o1 = dict(seeds=[f["seed"] for f in files],
          replay_identical_all=[all(c["model_identical"] and c["adam_identical"] for c in f["replay_checks"].values()) for f in files],
          native_steps=[[c["native_steps"] for c in f["replay_checks"].values()] for f in files])
hashes = [next(r["model_sha256"] for r in f["rows"] if r["arm"] == "uninterrupted" and r["requested_step"] == 600) for f in files]
o1["distinct_final_model_hashes"] = len(set(hashes))
o1["contrasts"] = []
for metric in ("frame_mse", "position_mse", "terminal_drift", "last_error"):
    for a, b in ((180, 300), (300, 600), (180, 600)):
        pairs = [(next(r["heldout"][metric] for r in f["rows"] if r["arm"] == "uninterrupted" and r["requested_step"] == a),
                  next(r["heldout"][metric] for r in f["rows"] if r["arm"] == "uninterrupted" and r["requested_step"] == b)) for f in files]
        if pairs:
            o1["contrasts"].append(contrast(f"held-out {metric}: step {b} minus step {a}", pairs,
                                            primary=(metric == "frame_mse" and (a, b) == (300, 600)), lower_is_better=True))
out["O1_oneiris"] = o1

# P1 Poseidon
p1 = []
for f in load("poseidon"):
    by = {}
    for r in f["rows"]:
        by.setdefault(r["seed"], {})[r["arm"]] = r
    for arm in ("aura", "chimera"):
        for metric in ("survived", "reward", "core_calls", "seconds"):
            pairs = [(float(v["core"][metric]), float(v[arm][metric])) for v in by.values()]
            p1.append(contrast(f"scarcity {f['scarcity']}: {arm} minus core {metric}", pairs, primary=metric == "survived"))
    p1.append(dict(contrast=f"scarcity {f['scarcity']}: core survival", mean=st.fmean(float(v["core"]["survived"]) for v in by.values()),
                   core_hash_unchanged=f["core_sha256"] == f["core_sha256_after"]))
out["P1_poseidon"] = p1

# T1 Tether
rows = [r for f in load("tether") for r in f["rows"]]
by = {}
for r in rows:
    by.setdefault(r["seed"], {})[r["arm"]] = r
t1 = []
for cond in ("damage_two_soft", "damage_two_correlated", "damage_two", "damage_common", "damage_one", "heldout_independent", "seen_correlated"):
    pairs = [(v["iit"]["metrics"][cond]["accuracy"], v["tether"]["metrics"][cond]["accuracy"]) for v in by.values() if "iit" in v and "tether" in v]
    if pairs:
        t1.append(contrast(f"{cond}: tether minus iit accuracy", pairs, primary=cond == "damage_two_soft"))
out["T1_tether"] = t1
out["T1_native_damage_two_disagreement"] = [x for f in load("tether") for x in f.get("native_damage_two_disagreement", [])]

# G1 Genesis
g1 = []
files = load("genesis")
for mode in ("frozen", "native"):
    for ctrl, trt in (("genetic", "plastic"), ("shuffled", "plastic"), ("genetic", "shuffled")):
        for metric in ("mean_food_eaten", "survival"):
            pairs = []
            for f in files:
                arm = {r["arm"]: r for r in f["rows"]}

                def val(a):
                    ev = [e[metric] for e in arm[a]["heldout"] if e["mode"] == mode or (a == "genetic" and e["mode"] == "frozen")]
                    return st.fmean(ev) if ev else None
                x, y = val(ctrl), val(trt)
                if x is not None and y is not None:
                    pairs.append((x, y))
            if pairs and not (mode == "native" and ctrl == "genetic" and trt == "shuffled"):
                g1.append(contrast(f"{mode} held-out {metric}: {trt} minus {ctrl}", pairs,
                                   primary=(mode == "frozen" and metric == "mean_food_eaten" and ctrl in ("genetic", "shuffled"))))
out["G1_genesis"] = g1
out["G1_training"] = [dict(seed=f["seed"], **{r["arm"]: dict(last_tick=r["train"]["last_tick"], generation=r["train"]["generation"],
                                                              population=r["train"]["population"]) for r in f["rows"]}) for f in files]

# R1 repairs
out["R1_repairs"] = {p.stem: {k: json.loads(p.read_text()).get(k) for k in
                              ("returncode", "wall_seconds", "native_counter_status", "repository_revision")} | {
    "result_files": len(json.loads(p.read_text())["result_files"]), "native_counter_rows": len(json.loads(p.read_text())["native_counters"])}
    for p in sorted((ROOT / "repair").glob("*.json")) if not p.stem.endswith("_repo")}

(ROOT / "effects.json").write_text(json.dumps(out, indent=2))
for k, v in out.items():
    items = v if isinstance(v, list) else v.get("contrasts", []) if isinstance(v, dict) else []
    for c in items:
        if c.get("primary"):
            print(k, "|", c["contrast"], "| n", c["n"], "| diff %.4f" % c["mean_difference"], "| CI", [round(x, 4) if x is not None else None for x in c["ci95"]])
