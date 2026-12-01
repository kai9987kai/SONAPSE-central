"""Campaign V GenesisEngine multi-generation study (extends Campaign III G1; same arms, founders and transplant protocol).

Training runs --train_ticks (default 12,000, ~20x C-III); at milestones 600/3000/6000/12000 the current survivors are
evaluated FROZEN in the same two unseen worlds. Training uses the NATIVE controlled generational mode
(generation_ticks 600: selection + crossover + mutation each generation; C-III used open-ecology mode, where births were too rare
for more than ~2 generations) (learning off), and generation, genome diversity (mean per-gene
variance) and lineage size are recorded -> evolutionary trajectories, not a single endpoint.

Original C-III description follows.
Campaign III study G1: GenesisEngine plastic vs genetic-only vs shuffled-reward populations in unseen worlds.

One world seed per job. Each arm starts from the SAME 36 founders (same Simulation seed) and runs the same
native ecological tick budget. Arms:
  genetic   : learning = none (selection and mutation only)
  plastic   : learning = reward (native reward-modulated plasticity)
  shuffled  : learning = reward, but each organism's reward signal is replaced by the reward of a random
              other living organism on that tick (seeded) -> same plasticity machinery, uninformative credit
Evaluation: surviving organisms are transplanted into two UNSEEN worlds (new food RNG; mirrored toxin and
obstacle layout), reproduction off, energy/age reset, 300 ticks:
  frozen : learning = none for every arm (tests what was stored in the controllers)
  native : each arm keeps its own rule (tests within-life adaptation)
Primary: frozen held-out mean food eaten per organism, plastic minus genetic, and plastic minus shuffled.
"""
import argparse
import hashlib
import json
import random
import subprocess
import sys
import time
from copy import deepcopy
from pathlib import Path

PIN = "a43099ef21e91b75b812e3eb883cb4f3813ab7c7"
TRAIN_TICKS, EVAL_TICKS, FOUNDERS = 600, 300, 36


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--genesis", type=Path, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--train_ticks", type=int, default=12000)
    a = ap.parse_args()
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=a.genesis, text=True).strip()
    if rev != PIN:
        raise SystemExit(f"GenesisEngine revision {rev} != {PIN}")
    sys.path.insert(0, str(a.genesis / "src"))
    import genesis.simulation as S

    native_step_brain = S.step_brain
    shuffle = {"on": False, "rng": None, "sim": None}

    def step_brain(brain, inputs, dt=0.1, learning="none", reward=0.0):
        if shuffle["on"] and learning == "reward":
            pool = [o["reward"] for o in shuffle["sim"].organisms if o["alive"]]
            if pool:
                reward = shuffle["rng"].choice(pool)
        return native_step_brain(brain, inputs, dt=dt, learning=learning, reward=reward)

    S.step_brain = step_brain

    def train(arm):
        cfg = dict(population=FOUNDERS, learning="none" if arm == "genetic" else "reward", food_density=0.65,
                   mode="controlled", generation_ticks=600)  # native generational selection: 12,000 ticks = 20 generations
        sim = S.Simulation(a.seed, cfg)
        founders = digest([o["genome"] for o in sim.organisms])
        shuffle.update(on=arm == "shuffled", rng=random.Random(a.seed * 7919 + 1), sim=sim)
        curve, milestones = [], []
        MS = {600, 3000, 6000, 12000, a.train_ticks}
        for _ in range(a.train_ticks // 50):
            sim.step(50)  # native step() deep-copies a view per call, so advance in 50-tick chunks
            if True:
                v = sim.view()["metrics"]
                curve.append(dict(tick=sim.tick, population=v["population"], mean_energy=v["mean_energy"],
                                  mean_fitness=v["mean_fitness"], births=v["births"], deaths=v["deaths"]))
            if sim.tick in MS:
                alive_now = [deepcopy(o) for o in sim.organisms if o["alive"]]
                saved = dict(shuffle)
                genes = [o["genome"] for o in alive_now]
                pairs = [(genes[x], genes[y]) for x in range(len(genes)) for y in range(x + 1, len(genes))][:300]
                div = sum(S.genome_distance(g1, g2) for g1, g2 in pairs) / len(pairs) if pairs else None  # native distance
                ev = [evaluate(alive_now, w, "none", arm) | dict(mode="frozen") for w in (a.seed + 500000, a.seed + 600000)] if alive_now else []
                shuffle.update(saved)
                milestones.append(dict(tick=sim.tick, generation=sim.generation, population=len(alive_now), lineage_size=len(sim.lineage),
                                       genome_diversity=div, frozen_heldout=ev, extinct=not alive_now))
                if not alive_now:
                    break
        shuffle["on"] = False
        snap = sim.snapshot()
        alive = [o for o in sim.organisms if o["alive"]]
        return sim, alive, dict(founders_sha256=founders, last_tick=sim.tick, generation=sim.generation,
                                lineage_size=len(sim.lineage), population=len(alive),
                                snapshot_state_hash=snap["state_hash"], curve=curve, milestones=milestones)

    def evaluate(organisms, world_seed, learning, arm):
        cfg = dict(population=max(1, min(FOUNDERS, len(organisms))), learning=learning, food_density=0.65,
                   mode="controlled", generation_ticks=10000)
        sim = S.Simulation(world_seed, cfg)
        for hazard in sim.world["toxins"] + sim.world["obstacles"]:
            hazard["x"] = 1000.0 - hazard["x"]
        slots = sim.organisms
        cohort = []
        for i, src in enumerate(organisms[:len(slots)]):
            o = deepcopy(src)
            fresh = slots[i]
            for key in ("x", "y", "angle", "energy", "health", "energy_ledger"):
                if key in fresh:
                    o[key] = deepcopy(fresh[key])
            o.update(age=0, food_eaten=0.0, distance=0.0, alive=True, reward=0.0, offspring=0, fitness=0.0)
            cohort.append(o)
        sim.organisms = cohort
        shuffle.update(on=(arm == "shuffled" and learning == "reward"), rng=random.Random(world_seed), sim=sim)
        sim.step(EVAL_TICKS)
        shuffle["on"] = False
        n = max(1, len(cohort))
        return dict(world_seed=world_seed, learning=learning, organisms=len(cohort),
                    mean_food_eaten=sum(o["food_eaten"] for o in sim.organisms) / n,
                    survival=sum(o["alive"] for o in sim.organisms) / n,
                    mean_energy=sum(max(o["energy"], 0) for o in sim.organisms) / n,
                    final_state_hash=sim.snapshot()["state_hash"])

    rows = []
    for arm in (["genetic", "plastic", "shuffled"] if a.seed % 2 else ["shuffled", "plastic", "genetic"]):
        t0 = time.perf_counter()
        _, alive, train_info = train(arm)
        train_sec = time.perf_counter() - t0
        own = "none" if arm == "genetic" else "reward"
        evals = []
        for w in (a.seed + 500000, a.seed + 600000):
            evals.append(evaluate(alive, w, "none", arm) | dict(mode="frozen"))
            if own != "none":
                evals.append(evaluate(alive, w, own, arm) | dict(mode="native"))
        rows.append(dict(seed=a.seed, arm=arm, train_ticks=a.train_ticks, train_seconds=train_sec, train=train_info,
                         heldout=evals, seconds=time.perf_counter() - t0))
    out = dict(genesis_revision=rev, seed=a.seed, rows=rows)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(out, indent=2))
    ticks = sum(r["train"]["last_tick"] + EVAL_TICKS * len(r["heldout"]) for r in rows)
    print(json.dumps({"steps": ticks, "native_counter": "genesis_simulation_ticks"}))


if __name__ == "__main__":
    main()
