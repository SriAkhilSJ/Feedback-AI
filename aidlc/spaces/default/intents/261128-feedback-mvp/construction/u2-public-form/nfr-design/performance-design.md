# Performance Design — u2-public-form

Requirements: NFR10.1–NFR10.6 (`../nfr-requirements/performance-requirements.md`).

**Upstream:** `nfr-requirements/performance-requirements.md` (NFR-P1–P6), `nfr-design/security-design.md` (the function), `functional-design/functional-spec.md` (WF6)

| Requirement | Mechanism | Cost |
|---|---|---|
| NFR-P2 — admission ≤ 150 ms p95 | One RPC: advisory lock, global sweep, one count, one `EXISTS`, two inserts | Five index touches on tables bounded by the hour |
| NFR-P3 — probe ≤ 80 ms p95 | One insert; the sweep rides the same call | Two index touches |
| NFR-P4 — input safety ≤ 10 ms | Two linear regex passes over ≤ 32 KB | Bounded by the body ceiling |
| NFR-P5 — every query index-backed | Indexes below, each leading with its predicate's column | — |
| NFR-P6 — 10 concurrent with distinct messages ⇒ 5 records, 5 events | The advisory lock serialises per `(workspace, caller)`; the 7th..10th see a full window | One wait, no retry storm |

## Indexes

```sql
CREATE INDEX idx_public_events_caller
    ON public.public_submission_events (workspace_id, caller_hash, accepted_at DESC);

CREATE INDEX idx_public_events_expiry
    ON public.public_submission_events (accepted_at);
```

The first serves the window count, the repeat check and the free-at lookup. The
second exists solely so the **global sweep** — which has no workspace predicate —
does not scan the table.

## Why the sweep is cheap rather than a scan

Every request deletes rows older than an hour. In steady state that is the handful
written just over an hour ago, found through `idx_public_events_expiry`; the
statement's cost follows the rows removed, not the rows present.

## Why the body ceiling is the performance control

NFR-P4's ceiling is only meaningful because NFR-S13 caps the body at 32 KB. Without
that cap, a caller chooses how much regex and JSON parsing to spend on a single
worker — the cheapest denial of service on the cheapest host. The cap runs first,
in `RequestGate`, before any parser sees the bytes.

## What is not engineered, and why

| Temptation | Why not |
|---|---|
| A process-local cache of slug → workspace | The free instance sleeps; a cache that survives nothing buys nothing and hides a stale flag |
| A connection pool sized above the default | One worker, one tenant of the database; the pool's latency is not the bottleneck |
| Batching the two inserts | They are already in one transaction; splitting them for throughput would break NFR-RL1 |
| A precomputed "window full" flag | It is the thing that races; the count under the lock is the guarantee |

## Measurement, honestly

NFR-P1 was withdrawn: this route has no end-to-end p95 in v1, because the only
latency that dominates — the ~30 s cold start — is the platform's and is handled at
the contract boundary (45 s client timeout). What the build will report is the
measured admission time on a seeded table, recorded, not asserted.
