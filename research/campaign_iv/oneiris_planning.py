"""Campaign V: does ONEIRIS's better prediction produce better decisions? (pinned 9416755, native code only)

Part 1 (--part utility): every Campaign IV checkpoint (continued_600/1200/2400 of 5 seeds) is evaluated with the native
  `evaluation.embodied` on 8 unseen test arenas x 32 agents x 24 steps under three policies: planning (native 3-step
  imagined lookahead), reactive (native greedy goal-direction policy, no imagination), oracle (true dynamics lookahead).
  Records success rate, mean reward, one-step prediction error during control, wall time per policy (planning cost).
Part 2 (--part horizon --seed S): train fresh models with the native trainer at training rollout horizon 1, 4, 8 for a
  matched 1,200 updates (equal updates; horizon-8 sees 8x more transition targets per update -- reported), then measure
  native held-out prediction (one-step, frame, drift) and embodied planning success vs reactive on the same arenas.
"""
import argparse, glob, json, subprocess, sys, time
from pathlib import Path

PIN = "941675510fc2b5bec17d763f97f879a3acdd1736"
ARENAS = (880101, 880102, 880103, 880104, 880105, 880106, 880107, 880108)
EVAL_SEEDS = (970001, 970002, 970003, 970004, 970005, 970006, 970007, 970008)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--oneiris", type=Path, required=True); ap.add_argument("--part", choices=["utility", "horizon"], required=True)
    ap.add_argument("--ckpt_glob", default=""); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=a.oneiris, text=True).strip() != PIN: raise SystemExit("pin mismatch")
    sys.path.insert(0, str(a.oneiris))
    import torch
    torch.set_num_threads(2)
    from sonapse_oneiris.checkpoints import read
    from sonapse_oneiris.evaluation import embodied, prediction
    import sonapse_oneiris.train as T

    def utility(model):
        out = {}
        for pol in ("planning", "reactive", "oracle"):
            t0 = time.perf_counter(); rs = [embodied(model, s, policy=pol) for s in ARENAS]
            num = [k for k, v in rs[0].items() if isinstance(v, (int, float))]
            out[pol] = {k: sum(r[k] for r in rs) / len(rs) for k in num} | {"wall_seconds": time.perf_counter() - t0}
        return out

    def predict(model):
        with torch.no_grad():
            sc = [{k: v for k, v in prediction(model, s, split="test").items() if isinstance(v, (int, float))} for s in EVAL_SEEDS]
        return {k: sum(x[k] for x in sc) / len(sc) for k in sc[0]}

    rows = []
    if a.part == "utility":
        for f in sorted(glob.glob(a.ckpt_glob)):
            model, meta, _ = read(f, True); model.eval()
            rows.append(dict(checkpoint=f, native_step=meta["step"], utility=utility(model)))
    else:
        base = dict(seed=a.seed, width=12, architecture="five", batch=48, streams=8, lr=0.006, save_every=400, updates=1200)
        work = a.output.parent / f"horizon_{a.seed}"; work.mkdir(parents=True, exist_ok=True)
        for h in (1, 4, 8):
            path = work / f"h{h}.scx"
            if path.exists(): path.unlink()
            t0 = time.perf_counter(); T.train(base | dict(horizon=h), path); sec = time.perf_counter() - t0
            model, meta, _ = read(path, True); model.eval()
            rows.append(dict(horizon=h, native_step=meta["step"], train_seconds=sec, transition_targets=1200 * 48 * h,
                             heldout=predict(model), utility=utility(model)))
    a.output.parent.mkdir(parents=True, exist_ok=True); a.output.write_text(json.dumps(dict(pin=PIN, part=a.part, rows=rows), indent=1))
    print(json.dumps({"steps": 3600 if a.part == "horizon" else 0, "native_counter": "oneiris_updates", "environment_interactions": len(rows) * 3 * 8 * 32 * 24}))


if __name__ == "__main__":
    main()
