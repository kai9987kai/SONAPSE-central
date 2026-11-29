"""Re-derive native training-step accounting for every archived NEXUS manifest.
Classes: nexus_loop (NEXUS-owned loop counted its own updates), emitted_counter (entrypoint printed steps/epochs),
defaulted_placeholder (old adapter recorded max(1, ...) with no native counter -> native count UNKNOWN),
requested_value_override (Campaign II launcher overwrote the count with the REQUESTED budget -> unverified),
historical_document_value (a steps figure quoted in an imported document, not an observed run),
failed/none (no steps). Native totals never include placeholders."""
import csv, json, sqlite3, sys, collections
from pathlib import Path
db, out = Path(sys.argv[1]), Path(sys.argv[2])
NEXUS_LOOPS = ("adapter:", "controlled_ablation", "campaign2_sonapse_factorial", "campaign2_supermix", "nexus_reference_baseline",
               "paired_", "c3_")
rows, totals = [], collections.Counter()
for eid, payload in sqlite3.connect(db).execute("select experiment_id, payload from experiments"):
    m = json.loads(payload)
    proto, rec, status = m.get("protocol", ""), int(m.get("training_steps") or 0), m.get("status")
    em = m.get("evaluation_metrics") or {}
    emitted = em.get("steps", em.get("epochs"))
    if status != "completed" or rec == 0 and emitted is None:
        cls, native = ("failed" if status == "failed" else "none"), 0
    elif proto.startswith(NEXUS_LOOPS) or proto.startswith("paired"):
        cls, native = "nexus_loop", rec
    elif emitted is not None and proto.startswith("historical"):
        cls, native = "historical_document_value", None
    elif emitted is not None:
        cls, native = "emitted_counter", int(emitted)
    elif rec <= 1:
        cls, native = "defaulted_placeholder", None
    else:
        cls, native = "requested_value_override", None  # launcher wrote the requested budget over the adapter count
    totals[cls + "_records"] += 1
    totals[cls + "_recorded_steps"] += rec
    totals[cls + "_native_steps"] += native or 0
    rows.append(dict(experiment_id=eid, protocol=proto, status=status, recorded_steps=rec, native_steps="" if native is None else native,
                     accounting_class=cls, emitted_counter="" if emitted is None else emitted))
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(sorted(rows, key=lambda r: r["experiment_id"]))
summary = dict(records=len(rows), recorded_total=sum(r["recorded_steps"] for r in rows),
               native_verified_total=sum(r["native_steps"] or 0 for r in rows if r["accounting_class"] in ("nexus_loop", "emitted_counter")),
               by_class={k: v for k, v in sorted(totals.items())})
out.with_suffix(".summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=1))
