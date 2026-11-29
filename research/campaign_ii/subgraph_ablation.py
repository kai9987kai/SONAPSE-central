"""Fixed-budget subgraph ablation on new cue families. One independent seed per job."""
import argparse
import json
from pathlib import Path

import numpy as np


def run(seed, arm, updates):
    rng = np.random.default_rng(seed)
    n = 64
    w = rng.normal(0, 0.12, (n, n))
    np.fill_diagonal(w, 0)
    cue = rng.random(n) > 0.70
    inputs = [np.where(rng.random(n) < 0.25, cue, rng.random(n) > 0.68).astype(float) for _ in range(4)]
    targets = [np.roll(x, 4 * i + 5) for i, x in enumerate(inputs)]
    noise = np.random.default_rng(seed + 1000000).normal(0, 0.35, (4, 32, n))
    test = np.clip(np.array(inputs)[:, None, :] + noise, 0, 1)
    importance = np.zeros_like(w)
    locked = np.zeros_like(w, dtype=bool)
    dend = np.zeros(n)
    edges = ~np.eye(n, dtype=bool)
    for step in range(1, updates + 1):
        phase = (step - 1) // (updates // 4)
        x = inputs[phase]
        drive = w @ x
        dend = 0.75 * dend + 0.25 * np.tanh(drive)
        error = targets[phase] - 1 / (1 + np.exp(-np.clip(drive + 0.35 * dend, -30, 30)))
        grad = np.outer(error, x)
        importance = 0.992 * importance + 0.008 * np.abs(grad * (np.abs(w) + 0.05))
        if step == updates // 4 + 1 and arm != "unlocked":
            candidates = np.flatnonzero(edges)
            k = round(0.15 * len(candidates))
            ids = candidates[np.argsort(importance.flat[candidates])[-k:]] if arm == "importance" else rng.choice(candidates, k, replace=False)
            locked.flat[ids] = True
        w += 0.022 * (grad - 0.004 * w) * (edges & ~locked)
        np.clip(w, -1.8, 1.8, out=w)
        if step % 40 == 0:
            w[(np.abs(w) <= np.percentile(np.abs(w[edges]), 20)) & ~locked] = 0
    # Reset inference state identically for all tasks to prevent task-order leakage.
    pred = 1 / (1 + np.exp(-np.clip(test @ w.T, -30, 30)))
    mse = np.mean((pred - np.array(targets)[:, None, :]) ** 2, axis=(1, 2))
    return dict(seed=seed, arm=arm, updates=updates, first_mse=mse[0], last_mse=mse[-1], mean_mse=mse.mean())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    rows = [run(args.seed, arm, budget) for budget in (400, 800) for arm in ("unlocked", "random", "importance")]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, indent=2))
    print(json.dumps({"steps": sum(row["updates"] for row in rows)}))
