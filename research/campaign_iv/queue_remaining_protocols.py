"""Queue the Campaign V protocols for previously protocol-less single-run repositories, and the GenesisEngine panel."""
import json, os, subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\kai99\Desktop\kjk")
c = json.loads((ROOT / "data/workspaces/c4_single_run_configs.json").read_text())
REP = ROOT / "data/reports/campaign_iv/replication"


def q(eid, repo, entry, args, hyp, prog="sonapse", t=3600):
    r = subprocess.run(["python", str(ROOT / "SONAPSE-central/research/campaign_iv/queue_c5.py"), eid, prog, repo, entry, str(t), hyp, "--", *args],
                       capture_output=True, text=True, cwd=ROOT)
    print(r.stdout.strip() or r.stderr.strip()[-300:])


def setout(a, eid):
    a = list(a); a[a.index("--output") + 1] = str(REP / f"{eid}.json"); return a


a = setout(c["CausalTrace-Lab"][0][2], "c4_rep_CausalTrace-Lab"); i = a.index("--setup")
a[i + 1] = "(()=>{const e=document.getElementById('seed'); e.value='7777'; e.dispatchEvent(new Event('input')); e.dispatchEvent(new Event('change')); run();})()"
q("c4_rep_CausalTrace-Lab", "CausalTrace-Lab", "research/campaign_iii/html_lab_bridge.py", a, "Independent CausalTrace study at seed 7777 via the lab seed field")
q("c4_rep_SONAPSE-FRACTAL", "SONAPSE-FRACTAL", "research/campaign_iii/html_lab_bridge.py",
  setout(c["SONAPSE-FRACTAL"][0][2], "c4_rep_SONAPSE-FRACTAL") + ["--world-offset", "10"], "Independent FRACTAL worlds 10-19 (C-III used 0-9)")
q("c4_repro_HYPERION-20", "HYPERION-20", "research/campaign_iii/html_lab_bridge.py", setout(c["HYPERION-20"][0][2], "c4_repro_HYPERION-20"),
  "Deterministic reproducibility rerun (seed hard-coded 119203; independent panel impossible without editing the page)")
q("c4_rep_supermix-archimedes", "supermix-archimedes", "research/campaign_iii/archimedes_heldout.py",
  setout(c["supermix-archimedes"][0][2], "c4_rep_supermix-archimedes") + ["--seed", "3030"], "Independent held-out sample (seed 3030) of the Archimedes graft ablation", prog="supermix", t=7200)
G = ROOT / "data/cache/repos/GenesisEngine"
for s in (91101, 91102, 91103, 91104, 91105, 91106):
    q(f"c5_genesis_s{s}", "GenesisEngine", "research/campaign_iv/genesis_multigen.py",
      ["--genesis", str(G), "--seed", str(s), "--train_ticks", "12000", "--output", str(ROOT / f"data/workspaces/c5_genesis/seed_{s}.json")],
      "GenesisEngine 20-generation evolution: genetic vs plastic vs shuffled reward, held-out frozen foraging at 4 milestones", t=7200)
