"""Campaign V: continual learning when replay is constrained -- matched STORAGE budgets (stored floats per seen class).

Same data/model/optimiser as protection_real_digits.py (UCI digits, 64-128-10 MLP, SGD 0.05, batch 32, 3 epochs/task,
split = class-incremental 5x2, permuted = domain-incremental 5 tasks). Budgets B in {0, 64, 128, 1280} floats/class.
Methods (all spend <= B floats per class; replay fraction of each batch = 0.5 when anything is stored):
  none                no memory
  raw                 B//64 raw examples per class (random)
  raw_prioritised     B//64 examples per class with the highest loss at task end (importance-prioritised replay)
  compressed          B//16 examples per class stored 2x2-mean-pooled (16 floats), nearest-upsampled for replay
  generative          per-class diagonal Gaussian (mean+var = 128 floats; only when B >= 128), samples replayed
  hard_mask_raw       raw buffer + top-10 % importance edges frozen per task (SONAPSE hard protection)
  soft_raw            raw buffer + importance-weighted anchor lambda=1 (the only non-diverging soft setting)
Metrics: final mean accuracy, old-task accuracy, plasticity (just-after-learning), forgetting, backward transfer
(BWT = mean(final_i - after_i)), forward transfer on permuted (accuracy on task t before training it minus chance),
stored floats, updates.
"""
import argparse, json
from pathlib import Path
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

BUDGETS = (0, 64, 128, 1280)
METHODS = ("none", "raw", "raw_prioritised", "compressed", "generative", "hard_mask_raw", "soft_raw")


def softmax(z):
    z = z - z.max(1, keepdims=True); e = np.exp(z); return e / e.sum(1, keepdims=True)


def pool(x):  # 8x8 -> 4x4 mean pool (16 floats)
    return x.reshape(-1, 4, 2, 4, 2).mean((2, 4)).reshape(-1, 16)


def unpool(z):
    return np.repeat(np.repeat(z.reshape(-1, 4, 4), 2, 1), 2, 2).reshape(-1, 64)


def run(seed, protocol, method, budget, epochs=3):
    X, y = load_digits(return_X_y=True); X = X / 16.0
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=seed)
    rng = np.random.default_rng(seed)
    if protocol == "split":
        data = [(Xtr[np.isin(ytr, c)], ytr[np.isin(ytr, c)], Xte[np.isin(yte, c)], yte[np.isin(yte, c)]) for c in ([0, 1], [2, 3], [4, 5], [6, 7], [8, 9])]
        perms = None
    else:
        perms = [np.arange(64)] + [rng.permutation(64) for _ in range(4)]
        data = [(Xtr[:, p], ytr, Xte[:, p], yte) for p in perms]
    P = [rng.normal(0, 0.1, (64, 128)), np.zeros(128), rng.normal(0, 0.1, (128, 10)), np.zeros(10)]
    imp = [np.zeros_like(p) for p in P]; omega = [np.zeros_like(p) for p in P]; anchor = [p.copy() for p in P]
    locked = [np.zeros_like(p, dtype=bool) for p in P]
    fwd = lambda Xs: softmax(np.maximum(Xs @ P[0] + P[1], 0) @ P[2] + P[3])
    acc = lambda Xs, ys: float((fwd(Xs).argmax(1) == ys).mean())
    mem = {}  # key -> (kind, payload, label)
    stored_floats = 0
    after, before, updates = [], [], 0
    use_mem = method != "none" and budget > 0 and not (method == "generative" and budget < 128)

    def sample_mem(k):
        keys = list(mem); out_x, out_y = [], []
        for _ in range(k):
            kind, pay, lab = mem[keys[rng.integers(len(keys))]]
            if kind == "raw": x = pay[rng.integers(len(pay))]
            elif kind == "pooled": x = unpool(pay[rng.integers(len(pay))][None])[0]
            else: x = np.clip(rng.normal(pay[0], np.sqrt(pay[1] + 1e-4)), 0, 1)
            out_x.append(x); out_y.append(lab)
        return np.array(out_x), np.array(out_y)

    for t, (xt, yt, xe, ye) in enumerate(data):
        before.append(acc(xe, ye))
        for _ in range(epochs):
            order = rng.permutation(len(xt))
            for i in range(0, len(order), 32):
                xb, yb = xt[order[i:i + 32]], yt[order[i:i + 32]]
                if use_mem and mem:
                    k = len(xb) // 2; mx, my = sample_mem(k)
                    xb = np.concatenate([xb[: len(xb) - k], mx]); yb = np.concatenate([yb[: len(yb) - k], my])
                h = np.maximum(xb @ P[0] + P[1], 0); pr = softmax(h @ P[2] + P[3]); pr[np.arange(len(yb)), yb] -= 1; pr /= len(yb)
                G = [xb.T @ ((pr @ P[2].T) * (h > 0)), ((pr @ P[2].T) * (h > 0)).sum(0), h.T @ pr, pr.sum(0)]
                for k_ in range(4):
                    imp[k_] = 0.99 * imp[k_] + 0.01 * np.abs(G[k_] * (np.abs(P[k_]) + 0.05))
                    g = G[k_] + (1.0 * omega[k_] * (P[k_] - anchor[k_]) if method == "soft_raw" else 0)
                    P[k_] -= 0.05 * g * ~locked[k_]
                updates += 1
        after.append(acc(xe, ye))
        if method == "soft_raw":
            for k_ in range(4): omega[k_] += imp[k_] / max(imp[k_].max(), 1e-12); anchor[k_] = P[k_].copy()
        if method == "hard_mask_raw":
            for k_ in (0, 2):
                free = np.flatnonzero(~locked[k_]); n = round(0.1 * locked[k_].size)
                locked[k_].flat[free[np.argsort(imp[k_].flat[free])[-n:]]] = True
        if use_mem:
            for c in np.unique(yt):
                xc = xt[yt == c]; key = (t, int(c))
                if method == "generative":
                    mem[key] = ("gauss", (xc.mean(0), xc.var(0)), int(c)); stored_floats += 128
                elif method == "compressed":
                    n = max(1, budget // 16); idx = rng.choice(len(xc), min(n, len(xc)), replace=False)
                    mem[key] = ("pooled", pool(xc[idx]), int(c)); stored_floats += 16 * len(idx)
                else:
                    n = max(1, budget // 64)
                    if method == "raw_prioritised":
                        loss = -np.log(fwd(xc)[np.arange(len(xc)), c] + 1e-9); idx = np.argsort(loss)[-n:]
                    else:
                        idx = rng.choice(len(xc), min(n, len(xc)), replace=False)
                    mem[key] = ("raw", xc[idx], int(c)); stored_floats += 64 * len(idx)
    final = [acc(d[2], d[3]) for d in data]
    return dict(seed=seed, protocol=protocol, method=method, budget_floats_per_class=budget, active=use_mem,
                stored_floats=stored_floats, updates=updates, final_acc=final, mean_final_acc=float(np.mean(final)),
                old_acc=float(np.mean(final[:-1])), plasticity_acc=float(np.mean(after)),
                bwt=float(np.mean([final[i] - after[i] for i in range(len(final) - 1)])),
                fwt=float(np.mean([before[i] - 0.1 for i in range(1, len(final))])) if protocol == "permuted" else None)


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--seed", type=int, required=True); p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    rows = [run(a.seed, pr, m, b) for pr in ("split", "permuted") for b in BUDGETS for m in METHODS if not (b == 0 and m != "none")]
    a.output.parent.mkdir(parents=True, exist_ok=True); a.output.write_text(json.dumps(rows))
    print(json.dumps({"steps": sum(r["updates"] for r in rows), "native_counter": "sgd_updates"}))
