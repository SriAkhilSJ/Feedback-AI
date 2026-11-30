# Reliability Requirements — u2-public-form

**Upstream:** `functional-design/functional-spec.md` (WF6, Failure paths), `functional-design/rules.md` (BR9.4, BR9.5, BR9.8), `inception/requirements-analysis/requirements.md` (NFR3, NFR7), `inception/contract-design/contract-summary.md` (C2)

| ID | Requirement | Target | Failure it prevents |
|---|---|---|---|
| NFR-RL1 | Admission is all-or-nothing | The event and the record are written in one transaction; either both exist or neither does | A stored record with no event under-counts the limit; an event with no record spends a slot on nothing |
| NFR-RL2 | A retried visitor cannot silently vanish | A repeat of the same message by the same caller inside the window answers 201 and stores nothing new (BR9.8) | The cold-start retry, and the double-click |
| NFR-RL3 | A stored submission survives a provider outage | The record is committed before any analysis, and the next run picks it up | A provider failure must never lose a visitor's message |
| NFR-RL4 | Every outcome is a named status, never a hang | 201 / 400 / 404 / 413 / 422 / 429 / 500 / 503, each with the four-field body; the client timeout is 45 s (C2/C9) | The free instance's ~30 s wake must look like a slow success, not a lost submission. 413 is the body ceiling (NFR-S13), 422 is a body that fails pydantic and 500 an unexpected error — both reach the route through `core/errors.py` today, so naming them is the only honest enumeration (review-01 R-18) |
| NFR-RL5 | A failed measurement refuses rather than admits | If the count cannot run, the route answers 503 and writes nothing | An unmetered path is worse than a refused one |
| NFR-RL6 | The route never half-applies after a positive answer | 201 is returned only after the commit | A visitor told "accepted" whose submission was rolled back |
| NFR-RL7 | Restart does not reset a limit | The window lives in Postgres | A free instance that sleeps must not hand out five more |
| NFR-RL8 | Deleting a workspace leaves nothing behind | `public_submission_events` cascades; probe rows carry no workspace and are swept by expiry | A deleted workspace's hashes outliving it |

## Degradation order

When the database is slow or unreachable, the route gives up in this order, because
each earlier failure is cheaper and safer than the next:

1. Refuse `503` before writing anything (NFR-RL5).
2. If the transaction fails, roll back and refuse `503` (NFR-RL1, NFR-RL6).
3. Never accept, then fail: there is no path that answers 201 and then loses the row.

## What this Unit does not promise

- **Delivery of the acknowledgement to a client that disappears.** If the visitor's
  connection drops mid-response, the record is stored and the limit consumed; that
  is the correct trade, and NFR-RL2 makes their retry safe.
- **Exactly-once across distinct messages.** A caller who sends two different
  messages gets two records, which is what they asked for.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR10.27 | NFR-RL1 |
| NFR10.28 | NFR-RL2 |
| NFR10.29 | NFR-RL3 |
| NFR10.30 | NFR-RL4 |
| NFR10.31 | NFR-RL5 |
| NFR10.32 | NFR-RL6 |
| NFR10.33 | NFR-RL7 |
| NFR10.34 | NFR-RL8 |

## Sources

- NFR3/NFR7 from `inception/requirements-analysis/requirements.md`.
- The 45 s timeout from `functional-design/functional-spec.md` > Contract
  amendments (C2/C9, `D4`).
- The cold-start behaviour from `aidlc/spaces/default/memory/team.md` > Deployment.
