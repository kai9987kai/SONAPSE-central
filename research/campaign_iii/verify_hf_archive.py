"""Cryptographic verification of a local evidence folder against a Hugging Face dataset path.
LFS files: local SHA-256 == Hub lfs.sha256. Regular files: local git-blob SHA-1 == Hub blob_id."""
import argparse, hashlib, json
from pathlib import Path
from huggingface_hub import HfApi

ap = argparse.ArgumentParser()
ap.add_argument("--repo", required=True); ap.add_argument("--remote", required=True)
ap.add_argument("--local", type=Path, required=True); ap.add_argument("--revision", default="main")
ap.add_argument("--output", type=Path, required=True)
a = ap.parse_args()
api = HfApi()
info = api.dataset_info(a.repo, revision=a.revision)
remote = {f.path[len(a.remote) + 1:]: f for f in api.list_repo_tree(a.repo, path_in_repo=a.remote, repo_type="dataset",
          revision=info.sha, recursive=True, expand=True) if hasattr(f, "blob_id")}
rows, ok = [], 0
local = {p.relative_to(a.local).as_posix(): p for p in a.local.rglob("*") if p.is_file()}
for rel in sorted(set(remote) | set(local)):
    r, p = remote.get(rel), local.get(rel)
    row = dict(path=rel, in_remote=r is not None, in_local=p is not None)
    if r and p:
        data = p.read_bytes()
        row["sha256"] = hashlib.sha256(data).hexdigest()
        if r.lfs:
            row.update(method="lfs_sha256", remote=r.lfs.sha256, match=r.lfs.sha256 == row["sha256"])
        else:
            blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            row.update(method="git_blob_sha1", local_blob=blob, remote=r.blob_id, match=blob == r.blob_id)
        ok += row["match"]
    rows.append(row)
summary = dict(repo=a.repo, remote_path=a.remote, commit=info.sha, compared=sum("match" in r for r in rows), matched=ok,
               mismatched=[r["path"] for r in rows if r.get("match") is False],
               local_only=[r["path"] for r in rows if not r["in_remote"]], remote_only=[r["path"] for r in rows if not r["in_local"]])
a.output.write_text(json.dumps(dict(summary=summary, files=rows), indent=2))
print(json.dumps(summary, indent=1))
