"""Campaign III study GB1: Graft-brain resumed historical state vs fresh, and multi-connectome graft vs single.

One (arm, world seed) per job, native `graftbrain.runtime.Simulation` (headless, webcam off, auto curriculum):
  resumed : the repository's committed trained checkpoint (state/graftbrain.pt, 16,530 steps) copied to a scratch
            path (the original is never written) and continued
  fresh8  : a fresh brain with the 8 default proxy connectomes grafted (same specs as the checkpoint)
  fresh1  : a fresh brain with a single proxy:flywire connectome
Budget: identical step count per arm. Outcomes come from the engine's own per-episode journal (return, outcome, task)
and success_rates(). NOTE: these are training-curriculum episodes, not a held-out task set.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_SPECS = ["proxy:flywire", "proxy:hemibrain", "proxy:malecns", "proxy:banc",
                 "proxy:optic-lobe", "proxy:manc", "proxy:fanc", "proxy:larval"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--pin", required=True)
    ap.add_argument("--arm", choices=["resumed", "fresh8", "fresh1"], required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--steps", type=int, default=6000)
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=a.repo, text=True).strip()
    if rev != a.pin:
        raise SystemExit(f"revision {rev} != {a.pin}")
    sys.path.insert(0, str(a.repo))
    from graftbrain.runtime import Simulation

    work = a.output.parent / f"{a.output.stem}_state"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    state = work / "graftbrain.pt"
    origin = a.repo / "state" / "graftbrain.pt"
    origin_sha = hashlib.sha256(origin.read_bytes()).hexdigest()
    if a.arm == "resumed":
        shutil.copyfile(origin, state)
    specs = DEFAULT_SPECS if a.arm != "fresh1" else ["proxy:flywire"]
    sim = Simulation(specs, str(state), 1500, False, 1e9, "auto", a.seed, 4, a.arm != "resumed")
    start_steps, start_episode = sim.total_steps, sim.world.episode
    t0 = time.perf_counter()
    curve = []
    for k in range(a.steps):
        sim.step_once()
        if (k + 1) % 500 == 0:
            curve.append(dict(step=k + 1, episodes=sim.world.episode - start_episode, loss=float(sim.agent.stats.get("loss", float("nan"))),
                              success={t: v for t, v in sim.world.success_rates().items() if v is not None}))
    secs = time.perf_counter() - t0
    journal = Path(sim.journal_path)
    episodes = [json.loads(l) for l in journal.read_text(encoding="utf-8").splitlines() if l.strip()] if journal.exists() else []
    episodes = [e for e in episodes if e.get("step", 0) > start_steps]
    if origin_sha != hashlib.sha256(origin.read_bytes()).hexdigest():
        raise SystemExit("original checkpoint changed")
    out = dict(arm=a.arm, seed=a.seed, repo_revision=rev, origin_checkpoint_sha256=origin_sha, specs=specs,
               start_total_steps=start_steps, end_total_steps=sim.total_steps, steps_run=a.steps, seconds=secs,
               episodes=episodes, n_episodes=len(episodes),
               mean_return=(sum(e["ret"] for e in episodes) / len(episodes)) if episodes else None,
               success_fraction=(sum(e.get("outcome") == "success" for e in episodes) / len(episodes)) if episodes else None,
               outcomes={o: sum(e.get("outcome") == o for e in episodes) for o in {e.get("outcome") for e in episodes}},
               final_success_rates={t: v for t, v in sim.world.success_rates().items() if v is not None}, curve=curve)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(out, indent=2, default=str))
    shutil.rmtree(work, ignore_errors=True)
    print(json.dumps({"steps": a.steps, "native_counter": "graftbrain_world_steps", "environment_interactions": a.steps}))


if __name__ == "__main__":
    main()
