"""Campaign V: SONAPSE-RECURSION across dynamics classes, with conventional baselines and a selective-simulation gate.

Uses the repository's own Host / scheduled_fit / train / reference / Domain / Physical (pinned 67753d7), unmodified.
Classes (native targets): smooth = rc, flow, rlc, motor; oscillatory = spring, pendulum, oscillator, linkage;
discontinuous = collision, ballistic, memory, register, dam_load, automaton; spiking = lif; plastic = plastic, associative.
NEXUS-added targets (same scalar-drive transition protocol, clearly labelled, not repository claims):
  chaotic_henon  : x' = 1 - 1.2 x^2 + y + 0.1 d,  y' = 0.3 x   (bounded chaotic regime)
  nonstationary  : spring whose stiffness drifts 1.0 -> 2.5 over the rollout (train only sees the start)
Per target and seed: the native training (`train`) gives host (nonlinear recurrent), linear (native linear control) and
scheduled (native scheduled-sampling host). Two independent drives: validation (seed+303) and test (seed+202, the native
protocol with the +0.6 step at 128). Baselines: zero/hold, linear, plus ridge AR(2) on true history (classical
one-step predictor rolled out autonomously). GATE: per target, pick the model with lowest VALIDATION autonomous RMSE;
report its TEST RMSE vs always-host and always-linear, and the model-size cost of choosing the host.
Closed loop: native discovery.closed_loop (hold / predict / confidence policies) on the same seeds.
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np

PIN = "67753d7bd0156a0722649794a1dad93d6142e768"
CLASSES = {"smooth": ["rc", "flow", "rlc", "motor"], "oscillatory": ["spring", "pendulum", "oscillator", "linkage"],
           "discontinuous": ["collision", "ballistic", "memory", "register", "dam_load", "automaton"],
           "spiking": ["lif"], "plastic": ["plastic", "associative"], "chaotic": ["chaotic_henon"], "nonstationary": ["nonstationary"]}


class Henon:
    size = 2
    def step(self, s, d):
        x, y = s; return np.clip(np.array([1 - 1.2 * x * x + y + 0.1 * d, 0.3 * x]), -3, 3)


class Drifting:
    size = 2
    def __init__(self): self.t = 0; self.horizon = 256
    def step(self, s, d):
        x, v = s; k = 1.0 + 1.5 * min(1.0, self.t / self.horizon); self.t += 1
        v += 0.12 * (d - k * x - 0.25 * v); x += 0.12 * v; return np.array([x, v])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--seeds", default="0-19"); ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=a.repo, text=True).strip() != PIN: raise SystemExit("pin mismatch")
    sys.path.insert(0, str(a.repo))
    from sonapse_recursion.emulation import train, signals, rmse
    from sonapse_recursion.targets import Circuit, Physical, reference
    from sonapse_recursion.domains import Domain
    from sonapse_recursion.discovery import closed_loop
    lo, hi = map(int, a.seeds.split("-")); seeds = range(lo, hi + 1)

    def make(kind, rng):
        if kind == "chaotic_henon": return Henon()
        if kind == "nonstationary": return Drifting()
        return Domain(kind) if kind in Domain.sizes else Physical(kind)

    def roll(model, drive, init): return model.rollout(drive, init)

    rows = []
    for kind in [k for ks in CLASSES.values() for k in ks]:
        cls = next(c for c, ks in CLASSES.items() if kind in ks)
        for s in seeds:
            rng = np.random.default_rng(s)
            tgt = make(kind, rng)
            if kind == "nonstationary": tgt.horizon = 10 ** 9  # training sees stationary stiffness 1.0 only
            host, linear, sched = train(tgt, s + 101)
            res = {}
            for split, dseed in (("val", s + 303), ("test", s + 202)):
                drive = signals(np.random.default_rng(dseed), 256)
                if split == "test": drive[128:136] += 0.6
                init = np.zeros(tgt.size)
                t2 = make(kind, rng)
                truth = reference(t2, drive, init)[1:]
                # AR(2) ridge on true teacher history (fit on this target's training regime via a fresh drive)
                tr_d = signals(np.random.default_rng(s + 404), 1024); tr_t = reference(make(kind, rng) if kind != "nonstationary" else Physical("spring"), tr_d, init)
                Xa = np.hstack([tr_t[1:-1], tr_t[:-2], tr_d[1:, None], np.ones((len(tr_d) - 1, 1))]); Ya = tr_t[2:]
                W = np.linalg.solve(Xa.T @ Xa + 1e-4 * np.eye(Xa.shape[1]), Xa.T @ Ya)
                prev, cur, ar = init.copy(), init.copy(), []
                for d in drive:
                    nxt = np.clip(np.concatenate([cur, prev, [d, 1.0]]) @ W, -8, 8); prev, cur = cur, nxt; ar.append(nxt)
                res[split] = dict(host=rmse(roll(host, drive, init), truth), linear=rmse(roll(linear, drive, init), truth),
                                  scheduled=rmse(roll(sched, drive, init), truth), hold=rmse(np.zeros_like(truth), truth),
                                  ar2=rmse(np.asarray(ar), truth))
            choice = min(("host", "linear", "scheduled", "ar2"), key=lambda m: res["val"][m])
            rows.append(dict(kind=kind, dyn_class=cls, seed=s, test=res["test"], val=res["val"], gate_choice=choice,
                             gate_test=res["test"][choice], host_bytes=int(host.readout.nbytes + host.projection.nbytes),
                             linear_bytes=int(linear.readout.nbytes + linear.projection.nbytes)))
    loop = [dict(seed=s, **closed_loop(s)) for s in seeds]
    a.output.parent.mkdir(parents=True, exist_ok=True); a.output.write_text(json.dumps(dict(pin=PIN, rows=rows, closed_loop=loop), indent=1))
    print(json.dumps({"steps": len(rows) * 512, "native_counter": "rollout_ticks"}))


if __name__ == "__main__":
    main()
