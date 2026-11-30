# Reliability Design — u1-walking-slice

**Stage:** NFR Design · **Unit:** U1 · **Date:** 2026-11-29

## Provider call

```text
with timeout(connect=30s, read=60s):
    try: call(payload)
    except transient: backoff(2s) -> call once more
    else: fail the run with the cause
```

No circuit breaker, by decision. A permanent provider outage means every run fails visibly, which is the correct behaviour for a single-tenant operator: each run states its own failure rather than a shared state blocking it.

## Run execution and heartbeat

The run executes in a background task. It writes a heartbeat after each file and each analysis batch, and updates its state at each transition. A poll reads the state; a run whose heartbeat is older than 15 minutes is marked failed with cause "stalled" by the poll or by the next press.

## Commit boundaries

| Step | Commit |
|---|---|
| Read one file | imported rows for that file, once |
| Analyse one batch | analysis results for that batch |
| Finish | terminal state and counts |

A crash between import and analysis leaves records that the next run analyses, because the analysis set is every record without a result for the current run. There is no window where a record is imported and then permanently invisible.

## Failure presentation

| Failure | What the person sees |
|---|---|
| Provider error | the run is `failed`, the cause is shown, Run analysis is enabled |
| Unreadable file | the run is `completed`, the file is named in its per-file result |
| Every row malformed | `completed_no_usable_records` and the dashboard is unchanged |
| Every row a duplicate | `completed` with the duplicate count |
| Database down | `/health` reports `database_connected: false`; writes fail with a clear error |
