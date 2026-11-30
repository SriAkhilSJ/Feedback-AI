# Observability Requirements — u1-walking-slice

**Stage:** NFR Requirements · **Unit:** U1 · **Date:** 2026-11-29
**Sources:** `requirements.md` (NFR9, NFR4), `functional-design/rules.md` (BR8.1, BR8.2)

| ID | Requirement | Pass condition |
|---|---|---|
| NFR9.2 (OR-1) | `GET /health` returns `status` and `database_connected`, and the flag is true only when a real query succeeds. | a stopped database yields `database_connected: false`; a started one yields `true` |
| NFR6.8 (OR-2) | Every run records its terminal state, its counts and its per-file outcomes. | a run can be explained from the database alone, without reading logs |
| NFR6.9 (OR-3) | Every failure is logged with its cause and surfaced in the product with an action. | a provider error appears in both places; the message names the cause |
| NFR4.5 (OR-4) | Logs carry no email, phone, handle, customer name or submitter address. | a fixture run through the failure path produces no such value in logs |
| NFR6.10 (OR-5) | The run lifecycle is observable while it happens: state transitions are visible through the poll. | a poll during a run shows `reading` then `analysing` |

## What is deliberately not built

- No metrics backend, no tracing, no dashboards: the free host offers no collector, and the run record plus the health probe answer "did it work" and "why did it fail" for this MVP.
- No alerting: the person is the only operator, and the product itself is where a failure surfaces.

## Why this is enough for v1

The walkthrough asks one question of observability — did the analysis actually run — and OR-1 and OR-2 answer it without a new service. The moment a second operator exists, OR-3's log context is the seed for real instrumentation.
