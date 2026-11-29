"""Campaign III study O1: independent ONEIRIS checkpoint continuation, one seed per job.

Arm U (uninterrupted): one native `train()` call to 600 updates; checkpoints captured at 180/300/600.
Arm R (resumed):       native train to 180 -> resume to 300 -> resume to 600 (same SCX file, native resume path).
For every checkpoint: native step counter from SCX metadata, SHA-256 over model tensors and over Adam tensors,
held-out prediction error (pixel, spatial MSE, drift) on identical unseen `test`-partition sequences.
Pass criteria: R and U tensors identical at 600 (deterministic replay); hashes differ across seeds (independence).
Requires the pinned SONAPSE-ONEIRIS checkout passed with --oneiris.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

PIN = "941675510fc2b5bec17d763f97f879a3acdd1736"
CAPTURE = (180, 300, 600)
EVAL_SEEDS = (970001, 970002, 970003, 970004)


def tensor_hash(arrays):
    h = hashlib.sha256()
    for name in sorted(arrays):
        h.update(name.encode())
        h.update(arrays[name].tobytes())
    return h.hexdigest()


def describe(path, read, prediction):
    model, meta, opt = read(path, True)
    import numpy as np
    model_arrays = {k: v.detach().cpu().numpy() for k, v in model.state_dict().items()}
    adam_arrays = {}
    for name, p in model.named_parameters():
        for key, val in opt.state.get(p, {}).items():
            adam_arrays[f"{name}/{key}"] = np.asarray(val.detach().cpu().numpy())
    import torch
    scores = []
    with torch.no_grad():
        for s in EVAL_SEEDS:
            r = prediction(model, s, split="test")
            scores.append({k: v for k, v in r.items() if isinstance(v, (int, float))})
    keys = sorted(set.intersection(*[set(s) for s in scores]))
    return dict(native_step=meta["step"], model_sha256=tensor_hash(model_arrays), adam_sha256=tensor_hash(adam_arrays),
                file_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                last_history=meta["history"][-1] if meta["history"] else None,
                heldout={k: sum(s[k] for s in scores) / len(scores) for k in keys}, heldout_per_sequence=scores)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--oneiris", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=a.oneiris, text=True).strip()
    if rev != PIN:
        raise SystemExit(f"ONEIRIS revision {rev} != pinned {PIN}")
    sys.path.insert(0, str(a.oneiris))
    import torch
    torch.set_num_threads(1)
    import sonapse_oneiris.train as T
    from sonapse_oneiris.checkpoints import read
    from sonapse_oneiris.evaluation import prediction

    work = a.output.parent / f"oneiris_{a.seed}_work"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    cfg = dict(seed=a.seed, width=12, architecture="five", batch=48, horizon=4, streams=8, lr=0.006, save_every=60)

    original_write = T.write
    captured = {}

    def capturing_write(path, model, config, step, optimizer=None, history=()):
        original_write(path, model, config, step, optimizer, history)
        if step in CAPTURE and Path(path).name == "U.scx":
            dst = work / f"U_{step}.scx"
            shutil.copyfile(path, dst)
            captured[step] = dst

    T.write = capturing_write
    t0 = time.perf_counter()
    T.train(cfg | dict(updates=600), work / "U.scx")
    u_sec = time.perf_counter() - t0
    T.write = original_write

    t0 = time.perf_counter()
    r_path = work / "R.scx"
    resumed = {}
    for i, target in enumerate(CAPTURE):
        T.train(cfg | dict(updates=target), r_path, resume=r_path if i else None)
        dst = work / f"R_{target}.scx"
        shutil.copyfile(r_path, dst)
        resumed[target] = dst
    r_sec = time.perf_counter() - t0

    rows = []
    for arm, files in (("uninterrupted", captured), ("resumed", resumed)):
        for step in CAPTURE:
            rows.append(dict(seed=a.seed, arm=arm, requested_step=step, **describe(files[step], read, prediction)))
    by = {(r["arm"], r["requested_step"]): r for r in rows}
    checks = {f"step_{s}": dict(model_identical=by[("uninterrupted", s)]["model_sha256"] == by[("resumed", s)]["model_sha256"],
                                adam_identical=by[("uninterrupted", s)]["adam_sha256"] == by[("resumed", s)]["adam_sha256"],
                                native_steps=[by[("uninterrupted", s)]["native_step"], by[("resumed", s)]["native_step"]])
              for s in CAPTURE}
    result = dict(seed=a.seed, oneiris_revision=rev, config=cfg, eval_seeds=EVAL_SEEDS, rows=rows, replay_checks=checks,
                  seconds=dict(uninterrupted=u_sec, resumed=r_sec))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2))
    native = sum(by[(arm, 600)]["native_step"] for arm in ("uninterrupted", "resumed"))
    print(json.dumps({"steps": native, "native_counter": "oneiris_scx_meta_step"}))


if __name__ == "__main__":
    main()
