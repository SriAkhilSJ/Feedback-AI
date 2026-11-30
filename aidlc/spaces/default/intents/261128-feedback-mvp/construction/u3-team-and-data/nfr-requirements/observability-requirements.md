# Observability Requirements — u3-team-and-data

**Upstream:** `functional-design/functional-spec.md` (WF7, WF8),
`functional-design/rules.md` (BR10.6, BR10.9), `functional-design/entities.md`
(RecordsExport, WorkspaceDeletion),
`inception/requirements-analysis/requirements.md` (NFR4, NFR9),
`inception/contract-design/contract-summary.md` (C6).

Two events in this Unit are worth a line in the log and nothing else is: **an export**
(a person took the workspace's data out, and how much of it) and **a deletion** (the
irreversible one). Both lines are written so that they answer the operational question
without recording the thing the export exists to protect.

| ID | Requirement | Target | Why |
|---|---|---|---|
| NFR-O1 | One line per export outcome, at a fixed shape | `[export] outcome=streamed workspace=ws-… role=owner rows=1240 bytes=812345 ms=2140 at=<ISO8601 Z>` on success; `outcome=refused workspace=… role=… records=61204 limit=50000 reason=too_large at=…` on the ceiling; `outcome=denied workspace=… role=member at=…` on a role refusal; `outcome=failed workspace=… role=… reason=count\|stream at=…` on a failure | `rows` and `bytes` are the two numbers that turn "exports are getting big" from a suspicion into a measurement, and `role` is what proves the gate is doing something. No record text, no name, no email — see NFR-S9 |
| NFR-O2 | One line per deletion outcome | `[delete] outcome=deleted workspace=ws-… role=owner at=…`; `outcome=denied workspace=… role=admin at=…`; `outcome=refused workspace=… role=owner reason=confirmation at=…`; `outcome=absent workspace=… role=owner at=…` for the second attempt | After a deletion the row is gone, so the log is the only remaining evidence that it was deleted, by whom, and that the confirmation gate was passed rather than skipped. `absent` is distinct from `deleted` on purpose: two `deleted` lines for one workspace would mean the cascade ran twice |
| NFR-O3 | A failure names its type and never its row | `reason=` carries a fixed token or `type(exc).__name__`; exception text is redacted before it is logged, and no traceback is logged for a database error | A `postgrest` error can quote the row that caused it, and this codebase already decided that trade once: `services/runs.py:1015-1020` logs the exception's type and redacts the message rather than dumping the record |
| NFR-O4 | The field vocabulary is fixed and greppable | The keys are exactly `outcome`, `workspace`, `role`, `rows`, `bytes`, `ms`, `records`, `limit`, `reason`, `at` — no prose, no free-form suffix, values never quoted | "How many exports were refused last week" has to be a search, not an act of reading. A field that changes name between two releases is a field that answers nothing across them |
| NFR-O5 | No new instrumentation, and `/health` is unchanged | Log fields only: no metrics client, no trace exporter, no dashboard (inherits NFR10.42, `u2-public-form`'s NFR-O8). `GET /health` gains no field from this Unit — the export's two settings both have working defaults (`EXPORT_PAGE_ROWS` 200, `EXPORT_MAX_RECORDS` 50000), so unlike U2's salt there is no configuration whose absence makes a route dead | A free tier has no Prometheus, and a health check that grows a field per feature becomes a configuration report. The distinguishing test for this Unit is simple: unset both settings and the export still works |

## The lines, exactly

```
INFO app.routes.records [export] outcome=streamed workspace=ws-3f9a2c81b4e7 role=owner rows=1240 bytes=812345 ms=2140 at=2026-11-29T09:52:11Z
INFO app.routes.records [export] outcome=refused workspace=ws-3f9a2c81b4e7 role=owner records=61204 limit=50000 reason=too_large at=2026-11-29T09:52:11Z
INFO app.routes.records [export] outcome=denied workspace=ws-3f9a2c81b4e7 role=member at=2026-11-29T09:52:11Z
INFO app.routes.workspaces [delete] outcome=deleted workspace=ws-3f9a2c81b4e7 role=owner at=2026-11-29T09:52:11Z
```

`role` is the caller's own role, which they can already read from `GET /workspaces`; it
is in the line because "a member tried to export" is a different operational fact from
"an owner exported 12,000 records", and neither is identifiable to a natural person.

## What an operator can answer with these lines alone

| Question | Answered by |
|---|---|
| Is anyone exporting at all, and how big do the files get? | `outcome=streamed` with `rows` and `bytes` |
| Is someone hitting the ceiling? | `outcome=refused reason=too_large` with `records` — and whether the limit is set for the customers this product actually has |
| Is the role gate being attempted by the wrong people, or is the SPA showing a button it should hide? | a run of `outcome=denied` for one workspace |
| Did a delete happen, and did it pass the confirmation gate? | `outcome=deleted` versus `outcome=refused reason=confirmation` |
| Is a delete being retried because the response was lost? | `outcome=deleted` followed by `outcome=absent` for the same workspace |
| Did the export fail, and where? | `outcome=failed` with `reason=count` (before the first byte) or `reason=stream` (mid-file, so the browser saw a failed download) |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR11.32 | NFR-O1 |
| NFR11.33 | NFR-O2 |
| NFR11.34 | NFR-O3 |
| NFR11.35 | NFR-O4 |
| NFR11.36 | NFR-O5 |

## Sources

- NFR4 (no personal data in logs) and NFR9 (`/health` proves something) from
  `inception/requirements-analysis/requirements.md`.
- The redaction precedent at `backend/app/services/runs.py:1015-1020` and
  `backend/app/core/redaction.py`.
- No metrics infrastructure and no scheduled job, from NFR10.42 and NFR10.25 of
  `u2-public-form`; the "a missing setting degrades `/health`" precedent is NFR10.38
  there, cited here to say this Unit deliberately does **not** need it.
- BR10.6 and BR10.9 from `functional-design/rules.md`, which name the two refusals these
  lines record.
