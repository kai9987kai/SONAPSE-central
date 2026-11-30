"""Campaign III: run Race-ai's own neuroevolution headlessly (no windows), deterministically.

Race-ai draws with turtle inside a Tk window and ends each generation on a 15 s wall-clock timer. This driver:
  * installs a no-op stand-in `turtle` module (RawTurtle/TurtleScreen accept any call, draw nothing);
  * passes a stub app object (fast_mode on; records the add_data_point fitness series the GUI would plot);
  * replaces `time.time` inside main.py with a simulated clock (60 frames = 1 s), so a generation is exactly 900 frames.
The `Game`, `Bot`, `NeuralNetwork`, selection and mutation code run unmodified.
Arms: mutation_rate 0.1 (the repository default) vs 0.0 (no variation, a selection-only control).
"""
import argparse
import hashlib
import importlib.util
import json
import random
import sys
import types
from pathlib import Path


class _Any:
    def __init__(self, *a, **k): pass
    def __getattr__(self, name): return _Any()
    def __call__(self, *a, **k): return _Any()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--generations", type=int, default=30)
    ap.add_argument("--mutation", type=float, required=True)
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()

    fake_turtle = types.ModuleType("turtle")
    fake_turtle.RawTurtle = _Any
    fake_turtle.TurtleScreen = _Any
    fake_turtle.Turtle = _Any
    sys.modules["turtle"] = fake_turtle

    src = a.repo / "main.py"
    spec = importlib.util.spec_from_file_location("race_main", src)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    clock = {"t": 0.0}
    mod.time = types.SimpleNamespace(time=lambda: clock["t"], sleep=lambda s: None)

    series = []

    class App:
        fast_mode = types.SimpleNamespace(get=lambda: True)
        def add_data_point(self, gen, fit): series.append({"generation": int(gen), "best_fitness": float(fit)})
        def __getattr__(self, name): return lambda *x, **k: None

    random.seed(a.seed)
    try:
        import numpy as np
        np.random.seed(a.seed)
    except ImportError:
        pass
    game = mod.Game(_Any(), App())
    game.mutation_rate = a.mutation
    game.start()
    frames = 0
    while game.generation <= a.generations and frames < a.generations * 1000:
        game.update()
        clock["t"] += 1 / 60
        frames += 1
    best = [s["best_fitness"] for s in series]
    out = dict(repo_sha256_main=hashlib.sha256(src.read_bytes()).hexdigest(), seed=a.seed, mutation_rate=a.mutation,
               generations_completed=game.generation - 1, frames=frames, series=series,
               final_best=best[-1] if best else None, mean_last5=sum(best[-5:]) / len(best[-5:]) if best else None,
               first_best=best[0] if best else None)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(out, indent=1))
    print(json.dumps({"steps": frames, "native_counter": "race_ai_simulation_frames"}))


if __name__ == "__main__":
    main()
