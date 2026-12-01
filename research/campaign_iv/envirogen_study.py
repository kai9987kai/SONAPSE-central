"""Campaign IV §5: EnviroGen ecosystem simulator, using only its own run_scenario/run_batch API (no learning endpoint).

Run one section per job (--section); each writes <output stem>_<section>.json so a timeout never loses other sections.
  A reproducibility : identical seed twice -> identical full trajectories (all three shipped scenarios)
  B seed replication: shipped example scenarios on 20 seeds each; do their named regimes hold beyond the shipped seed?
  C dt convergence  : stable_ecosystem at dt 1, 0.5, 0.25 to the same horizon (300 time units), 10 seeds
  D sensitivity     : plant_growth_rate x bot_count grid, 6 seeds per cell, 300 time units -> collapse boundary
  E long horizon    : stable_ecosystem to 3000 time units (10x), 5 seeds, trajectory every 100 steps
Native progress unit: simulation steps (reported per section).
"""
import argparse, json, statistics as st, sys, time
from dataclasses import replace
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True); ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--section", choices=list("ABCDE"), required=True)
    a = ap.parse_args(); sys.path.insert(0, str(a.repo / "src"))
    from envirogen.experiments import example_scenarios, run_scenario, run_batch
    ex = example_scenarios(); t0 = time.perf_counter(); steps = 0
    probe = run_scenario(replace(ex["stable_ecosystem"], steps=1))[-1]
    num = [k for k, v in probe.items() if isinstance(v, (int, float)) and not isinstance(v, bool) and k != "seed"]
    mean = lambda rows: {k: st.fmean(r[k] for r in rows) for k in num if k in rows[0]}
    sd = lambda rows: {k: st.pstdev([r[k] for r in rows]) for k in num if k in rows[0]}
    out = {"section": a.section, "metrics": num}
    if a.section == "A":
        out["reproducible"] = {}
        for n, c in ex.items():
            out["reproducible"][n] = run_scenario(c) == run_scenario(c); steps += 2 * c.steps
    elif a.section == "B":
        out["seed_replication"] = {}
        for n, c in ex.items():
            rows = run_batch(c, seeds=range(1000, 1020)); shipped = run_scenario(c)[-1]; steps += 21 * c.steps
            out["seed_replication"][n] = dict(shipped_seed={k: shipped[k] for k in num}, mean=mean(rows), sd=sd(rows), rows=rows)
    elif a.section == "C":
        out["dt_convergence"] = []
        for dt in (1.0, 0.5, 0.25):
            c = replace(ex["stable_ecosystem"], steps=int(300 / dt))
            rows = [run_scenario(replace(c, seed=s), dt=dt)[-1] for s in range(1000, 1010)]; steps += 10 * c.steps
            out["dt_convergence"].append(dict(dt=dt, steps=c.steps, mean=mean(rows), sd=sd(rows)))
    elif a.section == "D":
        grid = {"plant_growth_rate": [0.2, 0.35, 0.6, 1.0, 1.4], "bot_count": [10, 20, 40]}
        rows = run_batch(replace(ex["stable_ecosystem"], steps=300), seeds=range(2000, 2006), parameter_grid=grid); steps += len(rows) * 300
        cells = {}
        for r in rows: cells.setdefault((r["plant_growth_rate"], r["bot_count"]), []).append(r)
        out["sweep"] = [dict(plant_growth_rate=k[0], bot_count=k[1], mean=mean(v), sd=sd(v)) for k, v in cells.items()]
    else:
        out["long_horizon"] = []
        for s in range(3000, 3005):
            L = run_scenario(replace(ex["stable_ecosystem"], seed=s, steps=3000)); steps += 3000
            out["long_horizon"].append(dict(seed=s, trajectory=[{k: r[k] for k in num} for r in L[::100]]))
    out["seconds"] = time.perf_counter() - t0; out["simulation_steps"] = steps
    dst = a.output.with_name(f"{a.output.stem}_{a.section}.json"); dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({"steps": steps, "native_counter": "envirogen_simulation_steps"}))


if __name__ == "__main__":
    main()
