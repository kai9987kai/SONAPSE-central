# NEXUS core patches made during Campaign III

`nexus_research/` on the research PC is not under version control, so the patched files are snapshotted here.
They are drop-in replacements for `nexus_research/src/nexus_research/*` (package version 0.1.x, 2026-11-29).

| File | Change | Why |
|---|---|---|
| `adapters.py` | A successful process with no emitted `steps`/`epochs` counter records **0** steps plus a `native_counter_absent` flag (was `max(1, ...)`). | Placeholder step counts inflated the archive; 61 records carried a fake "1". |
| `acquisition.py` | Transient network errors on `git clone` (DNS, resets, timeouts) retry with 30/60/120/240 s backoff (env `NEXUS_NETWORK_WAITS` overrides). Fixed the timeout branch, which never advanced its retry counter. | A brief DNS outage failed four queued jobs within seconds. |
| `worker.py` | Holds a Windows `ES_SYSTEM_REQUIRED` power request only while a job runs, released afterwards. No settings change. | Modern Standby froze two jobs mid-run and turned them into false wall-clock timeouts. |
| `hf_sync.py` | Evidence sync skips `*_repo/`, `*_state/`, `*_work/` scratch copies. | The worker re-uploaded a 599 MB checkpoint that sat inside a fresh repo copy. |
| `worker.py` (2) | Per-date compute ledger (`data/daily_compute.json`) that survives restarts and resets at midnight. | A restart reset the 8 h cap to zero, and the counter never rolled over. |
| `tests/conftest.py` | Sets `NEXUS_NETWORK_WAITS=""` for unit tests. | Tests clone unreachable URLs deliberately; they should not wait 7.5 min. |

All 10 NEXUS unit tests pass with these files.
