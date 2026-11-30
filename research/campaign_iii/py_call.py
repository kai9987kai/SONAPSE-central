"""Campaign III: call a repository's own experiment function when it has no command-line entry point.

    python py_call.py --module benchmarks.suite --fn run_architecture_benchmarks --kwargs '{"seeds":[1,2,3]}' --out c3_out/r.json

Run with cwd = the pinned fresh copy of the repository (native_protocol puts src/ and the root on PYTHONPATH).
Only the repository's own function is called; nothing is modified.
"""
import argparse
import dataclasses
import hashlib
import importlib
import inspect
import json
import time
from pathlib import Path


def jsonable(x):
    if dataclasses.is_dataclass(x):
        return dataclasses.asdict(x)
    if isinstance(x, Path):
        return str(x)
    return repr(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--module", required=True)
    ap.add_argument("--fn", required=True)
    ap.add_argument("--kwargs", default="{}")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    mod = importlib.import_module(a.module)
    fn = getattr(mod, a.fn)
    kwargs = json.loads(a.kwargs)
    t0 = time.perf_counter()
    result = fn(**kwargs)
    src = Path(inspect.getsourcefile(mod))
    out = dict(module=a.module, fn=a.fn, kwargs=kwargs, module_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
               seconds=time.perf_counter() - t0, result=result)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, default=jsonable))
    print(json.dumps({"steps": 0, "native_counter": "function_evaluation"}))


if __name__ == "__main__":
    main()
