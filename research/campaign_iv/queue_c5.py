"""Queue one Campaign V job on the persistent worker (accounted compute).
python queue_c5.py EID PROGRAMME REPO_PROJECT ENTRYPOINT TIMEOUT_S "HYPOTHESIS" -- <cli args>
ENTRYPOINT is relative to SONAPSE-central (programme sonapse/shared) or SUPERMIX-central (supermix), at its current HEAD.
"""
import subprocess, sys, time
from pathlib import Path
from nexus_research.config import NexusConfig
from nexus_research.storage import NexusStore
from nexus_research.schemas import EvidenceQuality, ExperimentManifest, ExperimentStatus, Programme, RuntimeTier

eid, prog, project, entry, timeout, hyp = sys.argv[1:7]
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
central = "SUPERMIX-central" if prog == "supermix" else "SONAPSE-central"
rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=Path(r"C:\Users\kai99\Desktop\kjk") / central, text=True).strip()
url = f"https://github.com/kai9987kai/{central}"
s = NexusStore(NexusConfig.load())
if eid in {e.experiment_id for e in s.list_experiments()}:
    print("exists", eid); sys.exit()
s.upsert_experiment(ExperimentManifest(
    experiment_id=eid, project_id=f"github:kai9987kai/{project}", programme=Programme(prog), repository_url=url, git_revision=rev,
    adapter_version="0.1.0", protocol="c5_" + eid.split("_")[1], hypothesis=hyp, architecture_identity=project,
    dataset_identity="see driver docstring", baseline_identity="see driver docstring", random_seed=0,
    status=ExperimentStatus.QUEUED, runtime_tier=RuntimeTier.PILOT, evidence_quality=EvidenceQuality.CONTROLLED_EXPERIMENT,
    training_config={"seed": 0, "adapter": "original_repo_python", "repository_url": url, "entrypoint": entry, "skip_help_probe": True,
                     "cli_args": args, "timeout_sec": int(timeout), "campaign": "V"}))
time.sleep(0.02); print("queued", eid, rev[:7])
