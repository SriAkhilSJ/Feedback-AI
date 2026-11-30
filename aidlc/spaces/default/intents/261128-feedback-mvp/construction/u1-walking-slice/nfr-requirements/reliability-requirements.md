# Reliability Requirements — u1-walking-slice

**Stage:** NFR Requirements · **Unit:** U1 · **Date:** 2026-11-29
**Sources:** `functional-design/rules.md` (BR1.9, BR1.10, BR4.4), `requirements.md` (NFR6)

| ID | Requirement | Behaviour on failure | Verification |
|---|---|---|---|
| NFR6.1 (RR-1) | A run is idempotent; pressing Run analysis twice never double-counts a record. | duplicates are skipped and counted | re-run test |
| NFR6.2 (RR-2) | A run that has shown **no progress** for 15 minutes is marked failed with cause "stalled"; progress is a heartbeat the run updates per file and per analysis batch. | a healthy long run is never killed; a dead one clears itself | simulated stall test |
| NFR6.3 (RR-3) | A provider failure is retried once, then the run fails with its cause and a retry action. | no substitute sentiment is written | stubbed provider test |
| NFR6.4 (RR-4) | A failed run leaves the previous completed run's data intact on the dashboard. | readers never see a half-written state | test during an interrupted run |
| NFR6.5 (RR-5) | A run in which every row is malformed ends `completed_no_usable_records`; one in which every row was a duplicate ends `completed`. | the two are distinguishable | fixture tests |
| NFR6.6 (RR-6) | The API starts even if the provider key is missing; only analysis runs are refused, with the setting named. | the public form and `/health` keep working | startup test with the key unset |
| NFR9.1 (RR-7) | `/health` reports `database_connected` from a real query. | a constructed client never reports healthy | health test with the database stopped and started |
| NFR3.3 (RR-8) | The run executes off the request thread, so a poll returns within PR-3 while a run is in progress. | the poll stays responsive during analysis | concurrent poll test during a run |
| NFR6.7 (RR-9) | Every accepted file commits its imported rows before analysis starts, so a crash leaves records that the next run will analyse rather than losing them. | no record is imported and then never analysed | interrupted-run test |

## Recovery model

- **Where a run commits.** Each file commits its accepted rows as it is read; each analysis batch commits its results. Intermediate states are therefore observable, which is what OR-5 and RR-8 require — a single transaction for the whole run could not expose them.
- **Records left unanalysed.** Any record without an `AnalysisResult` for the current run joins the next run's analysis set, whatever its source, so a crash between import and analysis is repaired rather than stranded.
- **No automatic retry at the request layer.** A failed run is a new run: the person presses the button, and the duplicate rule makes that safe.
- **No queue.** The run executes in a background task inside the process, and its state is durable, so a restart leaves a run that RR-2 clears.
- **Rollback.** A failed analysis batch rolls back only that batch; the imported records stay, and the next run analyses them.
