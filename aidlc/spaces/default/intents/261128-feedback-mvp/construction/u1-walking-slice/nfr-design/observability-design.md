# Observability Design — u1-walking-slice

**Stage:** NFR Design · **Unit:** U1 · **Date:** 2026-11-29

## Logging standard

One structured line per event, JSON-shaped, with these fields and no others that can carry personal data:

```text
{ level, event, workspace_id, run_id, file_name?, count?, cause? }
```

Never: text, customer name, submitter name or email, raw provider payload.

File names are logged, and a file name that matches the email or @handle pattern is redacted before the line is written — an operator who names a file after a customer must not leak it through the log.

## Events worth a line

| Event | Level | Why |
|---|---|---|
| `run.started` | info | names the workspace and the file count |
| `run.file_unreadable` | warn | names the file and the cause |
| `run.provider_failed` | error | names the cause, never the text |
| `run.stalled` | warn | the 15-minute rule fired |
| `run.completed` | info | state and counts |
| `workspace.deleted` | info | the only destructive action |

## Health

`GET /health` runs a trivial query and returns `status` plus `database_connected`. The field is computed, not constructed: a stopped database yields false.

## What the run record answers

Everything a person would otherwise grep for: what the run did, which file failed, how many rows were skipped and how many were duplicates. That is why no metrics backend is added — the record is the dashboard for the one operator who exists.

## Deliberately absent

Metrics, tracing, alerting. Recorded as a deferred decision in `nfr-requirements/observability-requirements.md`, not an oversight.
