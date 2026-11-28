# SONAPSE-CENTRAL — Agent Retrieval & Research Guide

This repository is part of the **SONAPSE-CENTRAL & SUPERMIX-CENTRAL** unified NEXUS scientific evidence ecosystem.

## 5-Level Layered Evidence Retrieval
Future AI coding and research agents (Codex, Antigravity, ChatGPT) should retrieve evidence progressively without loading the entire archive into a single context:

1. **Level 1 — Executive Context:** Read `research/context_all_omnis-prime.md` and `research/SCIENTIFIC_REPORT_all.md`.
2. **Level 2 — Discipline Context:** Read `research/context_sonapse_general.md` and `research/sonapse_lineage.json`.
3. **Level 3 — Mechanism & Architecture Catalogue:** Query `research/mechanisms.json` and `research/architectures.json`.
4. **Level 4 — Scientific Evidence & Negative Results:** Query `Kai9987kai/SONAPSE-EVIDENCE` (Hugging Face dataset) or local `data/archive/historical_experiments/`, `data/archive/new_experiments/`, and `data/archive/negative_results/`.
5. **Level 5 — Original Sources & Checkpoints:** Retrieve original `.pdf`/`.docx`/`.md`/`.tex` papers from `Kai9987kai/NEXUS-RESEARCH-PAPERS` / `Kai9987kai/SONAPSE-RESEARCH` and `.scx`/`.npz` checkpoints from `Kai9987kai/SONAPSE-CHECKPOINTS`.

## Installing Shared Runtime
```bash
pip install -e ./packages/nexus_research
pip install -e .
```

## Key Rules
- Never pool configuration/seed/DOM-diagnostic keys with scientific outcome metrics.
- Always distinguish `original_repo_script` / `original_html_lab` runs from `nexus_reference_baseline` runs.
- Never delete unarchived results or bypass the `15.0 GiB` disk safety floor.
