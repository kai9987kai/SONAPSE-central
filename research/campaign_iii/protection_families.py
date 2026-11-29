"""Campaign III study M1: importance-based protection across independent task families and longer sequences.

Extends research/campaign_ii/subgraph_ablation.py (same plastic recurrent substrate, pruning and update rule)
from 4 tasks / single lock to 8 sequential tasks with protection applied after EVERY task.
Task families (independent target generators):
  roll  : circular shift (the original family)          perm : fixed random permutation
  xor   : x XOR fixed random mask                       proj : sign of a fixed random projection
Arms (equal update budget 1600 = 8 x 200, same init, same data, same 32 noisy test draws per task):
  unlocked | random (equal-count cumulative mask) | importance (cumulative top-importance mask)
  ewc_4 / ewc_40 (soft quadratic anchor weighted by the same importance, two prespecified strengths; no hard mask)
Protection budget: 6% of edges per completed task (cap 42% after 7 tasks).
Metrics: final MSE per task, average forgetting (final - just-after-learning), plasticity (MSE on each task
just after learning it), mean old-task MSE and last-task MSE.
"""
import argparse
import json
from pathlib import Path

import numpy as np

TASKS, PER_TASK, LOCK_FRAC, N = 8, 200, 0.06, 64


def targets_for(family, inputs, rng):
    out = []
    for i, x in enumerate(inputs):
        if family == "roll":
            out.append(np.roll(x, 4 * i + 5))
        elif family == "perm":
            out.append(x[rng.permutation(N)])
        elif family == "xor":
            out.append(np.logical_xor(x > 0.5, rng.random(N) > 0.5).astype(float))
        else:
            out.append((rng.normal(size=(N, N)) @ (x - 0.5) > 0).astype(float))
    return out


def evaluate(w, test, targets):
    pred = 1 / (1 + np.exp(-np.clip(test @ w.T, -30, 30)))
    return np.mean((pred - np.array(targets)[:, None, :]) ** 2, axis=(1, 2))


def run(seed, family, arm):
    rng = np.random.default_rng(seed)
    w = rng.normal(0, 0.12, (N, N))
    np.fill_diagonal(w, 0)
    cue = rng.random(N) > 0.70
    inputs = [np.where(rng.random(N) < 0.25, cue, rng.random(N) > 0.68).astype(float) for _ in range(TASKS)]
    targets = targets_for(family, inputs, np.random.default_rng(seed + 31337))
    noise = np.random.default_rng(seed + 1000000).normal(0, 0.35, (TASKS, 32, N))
    test = np.clip(np.array(inputs)[:, None, :] + noise, 0, 1)
    mask_rng = np.random.default_rng(seed + 4242)
    importance = np.zeros_like(w)
    locked = np.zeros_like(w, dtype=bool)
    anchor, omega = w.copy(), np.zeros_like(w)
    dend = np.zeros(N)
    edges = ~np.eye(N, dtype=bool)
    just_after, curve = [], []
    for step in range(1, TASKS * PER_TASK + 1):
        phase = (step - 1) // PER_TASK
        x = inputs[phase]
        drive = w @ x
        dend = 0.75 * dend + 0.25 * np.tanh(drive)
        error = targets[phase] - 1 / (1 + np.exp(-np.clip(drive + 0.35 * dend, -30, 30)))
        grad = np.outer(error, x)
        importance = 0.992 * importance + 0.008 * np.abs(grad * (np.abs(w) + 0.05))
        update = grad - 0.004 * w
        if arm.startswith("ewc"):
            update = update - float(arm.split("_")[1]) * omega * (w - anchor)
        w += 0.022 * update * (edges & ~locked)
        np.clip(w, -1.8, 1.8, out=w)
        if step % 40 == 0:
            w[(np.abs(w) <= np.percentile(np.abs(w[edges]), 20)) & ~locked & (omega == 0)] = 0
        if step % PER_TASK == 0:
            mse = evaluate(w, test, targets)
            just_after.append(float(mse[phase]))
            curve.append(dict(update=step, task_mse=mse.tolist()))
            if phase < TASKS - 1:
                free = np.flatnonzero(edges & ~locked)
                k = round(LOCK_FRAC * edges.sum())
                if arm == "importance":
                    locked.flat[free[np.argsort(importance.flat[free])[-k:]]] = True
                elif arm == "random":
                    locked.flat[mask_rng.choice(free, k, replace=False)] = True
                elif arm.startswith("ewc"):
                    omega = omega + importance / max(importance.max(), 1e-12)
                    anchor = w.copy()
    final = evaluate(w, test, targets)
    forgetting = [float(final[i] - just_after[i]) for i in range(TASKS - 1)]
    return dict(seed=seed, family=family, arm=arm, updates=TASKS * PER_TASK, locked_fraction=float(locked[edges].mean()),
                final_mse=final.tolist(), plasticity_mse=just_after, mean_old_mse=float(final[:-1].mean()),
                last_mse=float(final[-1]), mean_forgetting=float(np.mean(forgetting)), first_mse=float(final[0]), curve=curve)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--seed", required=True, type=int)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    rows = [run(a.seed, fam, arm) for fam in ("roll", "perm", "xor", "proj") for arm in ("unlocked", "random", "importance", "ewc_4", "ewc_40")]
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(rows, indent=2))
    print(json.dumps({"steps": sum(r["updates"] for r in rows), "native_counter": "plasticity_updates"}))
