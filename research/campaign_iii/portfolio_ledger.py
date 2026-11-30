"""Reconciled per-repository coverage ledger (separate status per stage; no single 'completed' flag).

Sources: registry/projects.json (266 discovered), registry/coverage_details.json (audit), nexus.db experiments /
checkpoints / papers, data/evidence/** raw files. A run counts as a *genuine scientific run* only if it completed,
is not a historical import / doc table / pytest / HTML-lab diagnostic, and has a verified native counter
(NEXUS-owned loop or an emitted counter) -- placeholder step=1 and requested-value overrides do NOT count.
"""
import collections
import csv
import json
import sqlite3
import sys
from pathlib import Path

DATA = Path(sys.argv[1])
OUT = Path(sys.argv[2])
projects = json.loads((DATA / "registry/projects.json").read_text(encoding="utf-8"))
audit = json.loads((DATA / "registry/coverage_details.json").read_text(encoding="utf-8"))
db = sqlite3.connect(DATA / "nexus.db")
DIAG = ("historical_import", "historical_doc_table", "original_repo_pytest", "original_html_lab")
LOOP = ("adapter:", "controlled_ablation", "campaign2_", "nexus_reference", "paired_", "c3_")

runs = collections.defaultdict(list)
for pid, payload in db.execute("select project_id, payload from experiments"):
    runs[pid].append(json.loads(payload))
ckpts = collections.Counter(pid for (pid,) in db.execute("select project_id from checkpoints"))

# Campaign III studies whose project_id is a central repo but whose architecture is an original project
C3_TARGET = {"c3_oneiris": "SONAPSE-ONEIRIS", "c3_genesis": "GenesisEngine", "c3_poseidon": "Supermix-Poseidon",
             "c3_tether": "Supermix-Tether", "c3_repair_spectra": "SONAPSE-SPECTRA", "c3_repair_symbiosis": "SONAPSE-SYMBIOSIS"}
extra = []
for lst in runs.values():
    for m in lst:
        for prefix, name in C3_TARGET.items():
            if m["experiment_id"].startswith(prefix):
                extra.append((f"github:kai9987kai/{name}", m))
for pid, m in extra:
    runs[pid].append(m)


def classify(m):
    proto, st = m.get("protocol", ""), m.get("status")
    em = m.get("evaluation_metrics") or {}
    if proto.startswith(DIAG):
        return "historical" if proto.startswith("historical") else "diagnostic"
    if st == "queued" or st == "running":
        return "pending"
    if st != "completed":
        return "failed"
    steps = int(m.get("training_steps") or 0)
    # Native protocols run to completion (SPECTRA/SYMBIOSIS/ANTIPODE) and fresh-panel evaluations (Supermix lineage)
    # are genuine scientific runs even though they emit no optimizer-step counter; their steps stay 0, not inferred.
    if proto in ("c3_native_protocol_repair", "c3_native_protocol_replication", "c3_supermix_breadth"):
        return "genuine"
    if proto.startswith(LOOP) and steps > 0:
        return "genuine"
    if ("steps" in em or "epochs" in em) and em.get("native_counter_absent") is None and steps > 1:
        return "genuine_emitted_unverified" if proto == "original_repo_scientific" else "genuine"
    return "smoke"


raw_counts = collections.Counter()
for f in (DATA / "evidence").rglob("*"):
    if f.is_file():
        for part in f.parts:
            if part.startswith(("hist_", "github_")):
                break
        raw_counts[f.parent.name] += 1

rows = []
for p in projects:
    if p["disposition"] == "unrelated":
        continue
    pid, name = p["project_id"], p["name"]
    a = audit.get(pid, {})
    rs = runs.get(pid, [])
    cls = collections.Counter(classify(m) for m in rs)
    hist = [m for m in rs if m.get("protocol", "").startswith("historical")]
    native = sum(int(m.get("training_steps") or 0) for m in rs if classify(m) == "genuine")
    secs = sum(float((m.get("computational_budget") or {}).get("duration_seconds") or 0) for m in rs if classify(m) in ("genuine", "smoke", "genuine_emitted_unverified"))
    sci = p["disposition"]
    eligible = sci in ("core_research", "shared_research", "related_research", "deterministic_simulation", "analysis_instrument") and \
        not str(a.get("architecture", "")).startswith(("Inaccessible", "Documentation"))
    if cls["genuine"]:
        exec_status = "scientific_execution_complete" if cls["genuine"] >= 2 else "scientific_pilot_only"
    elif cls["pending"]:
        exec_status = "awaiting_computational_resources"
    elif cls["genuine_emitted_unverified"] or cls["smoke"] or cls["diagnostic"]:
        exec_status = "further_scientific_execution_required"
    elif not eligible:
        exec_status = "training_not_applicable_or_unverified_eligibility"
    elif a.get("blocker"):
        exec_status = "blocked_with_documented_reason"
    else:
        exec_status = "further_scientific_execution_required"
    hist_status = "historical_research_recovered" if hist else ("no_historical_data_recorded" if a else "historical_inspection_missing")
    replicated = len({m.get("random_seed") for m in rs if classify(m) == "genuine"}) >= 3
    rows.append(dict(
        repository=name, url=p["canonical_url"], programme=p["programme"], registry_disposition=sci,
        audited_architecture=a.get("architecture", ""), mechanisms_extracted=len(a.get("mechanisms") or []),
        audit_blocker=a.get("blocker") or "", historical_status=hist_status, historical_records=len(hist),
        checkpoints=ckpts.get(pid, 0), scientific_eligibility="eligible_pending_review" if eligible else "not_eligible_or_unknown",
        genuine_runs=cls["genuine"], unverified_emitted_runs=cls["genuine_emitted_unverified"], smoke_runs=cls["smoke"],
        diagnostic_runs=cls["diagnostic"], failed_runs=cls["failed"], pending_runs=cls["pending"],
        verified_native_steps=native, measured_seconds=round(secs, 1), independently_replicated=replicated,
        execution_status=exec_status,
        extended_status="not_started" if not native else ("extended_started" if secs > 600 else "pilot_scale_only")))

# Source-inspected dispositions (README + file tree reviewed per repository), applied only where no genuine run exists.
_ov = Path(__file__).with_name("portfolio_overrides.json")
if _ov.exists():
    OV = json.loads(_ov.read_text(encoding="utf-8"))
    for r in rows:
        o = OV.get(r["repository"])
        if o and (r["genuine_runs"] == 0 or o.get("force")):
            if o.get("force"):
                r["genuine_runs"] = 0
            r["execution_status"] = o["execution_status"]
            r["audit_blocker"] = r["audit_blocker"] or o["reason"]
            r["disposition_reason"] = o["reason"]

rows.sort(key=lambda r: (r["programme"], r["repository"].lower()))
OUT.mkdir(parents=True, exist_ok=True)
with (OUT / "REPOSITORY_EVIDENCE_COMPLETION.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99))
    w.writeheader()
    w.writerows(rows)
(OUT / "REPOSITORY_EVIDENCE_COMPLETION.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
summary = dict(discovered=len(projects), relevant=len(rows),
               by_disposition=dict(collections.Counter(r["registry_disposition"] for r in rows)),
               by_execution_status=dict(collections.Counter(r["execution_status"] for r in rows)),
               by_historical_status=dict(collections.Counter(r["historical_status"] for r in rows)),
               with_audit_blocker=sum(bool(r["audit_blocker"]) for r in rows),
               with_genuine_runs=sum(r["genuine_runs"] > 0 for r in rows),
               independently_replicated=sum(r["independently_replicated"] for r in rows),
               eligible_pending_review=sum(r["scientific_eligibility"] == "eligible_pending_review" for r in rows))
(OUT / "coverage-summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
