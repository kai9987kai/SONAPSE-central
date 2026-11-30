"""Campaign III repair R1: run a native SPECTRA / SYMBIOSIS tier exactly as the original repository defines it.

Corrects the three Campaign II failures (a 15 s `--help` probe started the real workload and was killed):
  * no help probe; the original script is invoked directly with its own arguments
  * fresh output paths: the pinned checkout is copied to a new run directory, so no stale results or resume state
  * every result file the tier writes is preserved and SHA-256 hashed
  * native counters are extracted from the written rows (epochs / steps / updates per arm-seed row),
    never defaulted; if none exist the receipt says so explicitly
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

COUNTER_KEYS = ("epochs_completed", "completed_epochs", "epochs", "training_steps", "steps", "updates", "n_updates")


def walk(obj, path=""):
    if isinstance(obj, dict):
        yield path, obj
        for k, v in obj.items():
            yield from walk(v, f"{path}/{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, f"{path}[{i}]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--pin", required=True)
    ap.add_argument("--script", default="", help="repo-relative script path")
    ap.add_argument("--module", default="", help="run `python -m MODULE` with the fresh copy's src/ on PYTHONPATH instead of a script")
    ap.add_argument("--results", required=True, help="results directory the tier writes, relative to repo")
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--timeout", type=int, default=3000)
    ap.add_argument("--exclude", default="", help="comma list of repo-relative dirs NOT copied (e.g. archived checkpoints) so state is regenerated")
    ap.add_argument("--inject", action="append", default=[], help="SRC=DEST: copy a declared variant file into the fresh copy before running (recorded with its hash)")
    ap.add_argument("--interpreter", default="", help="run the script with this executable (e.g. node) instead of Python")
    ap.add_argument("--extra-files", default="", help="comma list of repo-relative output files outside --results to hash and keep")
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=a.repo, text=True).strip()
    if rev != a.pin:
        raise SystemExit(f"revision {rev} != {a.pin}")
    run_dir = a.output.parent / (a.output.stem + "_repo")
    if run_dir.exists():
        shutil.rmtree(run_dir)
    excluded = [x for x in a.exclude.split(",") if x]

    def ignore(dirpath, names):
        rel = Path(dirpath).resolve().relative_to(a.repo.resolve()).as_posix()
        return [n for n in names if n == ".git" or (f"{rel}/{n}" if rel != "." else n) in excluded]

    shutil.copytree(a.repo, run_dir, ignore=ignore)
    stale = run_dir / a.results
    if stale.resolve() == run_dir.resolve():
        raise SystemExit("--results must be a subdirectory of the repository, never its root")
    if stale.exists():
        shutil.rmtree(stale)
    stale.mkdir(parents=True, exist_ok=True)  # tools that write INTO the results dir expect it to exist
    injected = {}
    for spec in a.inject:
        src, dest = spec.split("=", 1)
        target = run_dir / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
        injected[dest] = hashlib.sha256(target.read_bytes()).hexdigest()
    t0 = time.perf_counter()
    import os
    env = dict(os.environ)
    # The fresh copy's src/ (if any) and root are importable for both modes, as an editable install would be.
    env["PYTHONPATH"] = os.pathsep.join([str(run_dir / "src"), str(run_dir)] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
    if a.module:
        cmd = [sys.executable, "-m", a.module]
    else:
        cmd = [shutil.which(a.interpreter) or a.interpreter, a.script] if a.interpreter else [sys.executable, a.script]
    proc = subprocess.run([*cmd, *[x for x in a.args if x != "--"]], cwd=run_dir, capture_output=True,
                          text=True, timeout=a.timeout, env=env)
    wall = time.perf_counter() - t0
    files, counters = {}, []
    res = run_dir / a.results
    for f in sorted(res.rglob("*")) if res.exists() else []:
        if f.is_file():
            rel = f.relative_to(run_dir).as_posix()
            files[rel] = dict(sha256=hashlib.sha256(f.read_bytes()).hexdigest(), bytes=f.stat().st_size)
            if f.suffix in (".json", ".jsonl"):
                docs = []
                try:
                    docs = [json.loads(f.read_text())] if f.suffix == ".json" else [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
                except (ValueError, UnicodeDecodeError):
                    pass
                for d in docs:
                    for p, node in walk(d):
                        for k in COUNTER_KEYS:
                            if isinstance(node.get(k), (int, float)) and not isinstance(node.get(k), bool) and ("seed" in node or "arm" in node):
                                counters.append(dict(file=rel, path=p, key=k, value=node[k], seed=node.get("seed"), arm=node.get("arm")))
    for rel in [x for x in a.extra_files.split(",") if x]:
        f = run_dir / rel
        if f.is_file():
            files[rel] = dict(sha256=hashlib.sha256(f.read_bytes()).hexdigest(), bytes=f.stat().st_size)
    receipt = dict(repository_revision=rev, excluded_from_copy=excluded, injected_files=injected, script=a.script or f"-m {a.module}", args=a.args, returncode=proc.returncode, wall_seconds=wall,
                   stdout_tail=proc.stdout[-6000:], stderr_tail=proc.stderr[-3000:], result_files=files,
                   native_counters=counters, native_counter_status="found" if counters else "absent_in_native_rows")
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(receipt, indent=2))
    # Count one unit per arm-seed row using the first native counter key found in that row (no double counting).
    seen, total = set(), 0
    for c in counters:
        key = (c["file"], c["path"])
        if key not in seen:
            seen.add(key)
            total += int(c["value"])
    print(json.dumps({"steps": total, "native_counter": counters[0]["key"] if counters else "absent",
                      "returncode": proc.returncode, "result_files": len(files)}))
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)


if __name__ == "__main__":
    main()
