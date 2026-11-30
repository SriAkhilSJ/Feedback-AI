# Performance Requirements — u2-public-form

**Upstream:** `functional-design/functional-spec.md` (WF6), `functional-design/rules.md` (BR9.4, BR9.10), `inception/requirements-analysis/requirements.md` (NFR3), `inception/contract-design/contract-summary.md` (C2), `codekb/AI-Feedback-Intelligence-System/technology-stack.md`

The public route is the only one a stranger can call at will, so its cost has to
be bounded by design rather than by good manners. Every number below is a target
with a stated measurement; none is a wish.

| ID | Requirement | Target | Why this number | How it is measured |
|---|---|---|---|---|
| NFR-P1 | Server-side admission latency | ≤ 150 ms p95 (NFR-P2 below is the same measurement) | This route's latency has **no end-to-end p95 in v1**: NFR3's 5 s is a dashboard figure over 1,500 pre-analysed records and excludes the cold start, which is the only latency this route really adds. Stating a target that no run can fail would be an observation dressed as a requirement (review-01 R-12). What can be measured is the work this code does | `TestClient` timing over 50 sequential submissions against a scratch database; recorded in the build report, not asserted |
| NFR-P2 | The admission function itself | ≤ 150 ms p95 with 1,000 events in the window | One indexed count, one delete, two inserts inside one lock | Seeded table; the plan asserted with `enable_seqscan = off` so the planner's cost choice cannot fail a correct query (review-01 R-13) |
| NFR-P3 | The probe (404) path | ≤ 80 ms p95 | One indexed count and one insert, no workspace work | Same harness |
| NFR-P4 | Input safety check (mask + identifier guard) | ≤ 10 ms for a 5,000-character message | Single-regex passes over a bounded string | Unit test over a worst-case string with a generous margin |
| NFR-P5 | Any query this Unit issues | Index-backed and bounded by the one-hour window | An unbounded read on an anonymous route is a denial-of-service surface | The indexes are asserted to exist and to lead with the predicate's columns; `EXPLAIN` of the statements inside the function is checked with `auto_explain` or a per-statement `EXPLAIN`, because a plan of the function call does not show its body (review-01 R-13) |
| NFR-P6 | Concurrent admission | 10 parallel submissions carrying **10 distinct messages** produce exactly 5 records and 5 events | FR3.4 is a guarantee, and a lock is only correct if it is tested. Distinct messages matter: under BR9.8 ten identical ones yield one record and one event, so the original expectation was untestable (review-01 R-11) | **Where it runs:** against `SUPABASE_TEST_URL`, a scratch Supabase project whose rows are disposable. The repository has no test database today and the only project is production, so this test is marked `requires_test_db` and skipped when the variable is absent — and when it is absent the concurrency claim is reported as **unproven**, not as passing. A mock cannot verify a lock |

## What is deliberately not a performance requirement

- **Cold start.** The free instance's ~30 s wake is the platform's, not this
  Unit's; it is handled at the contract boundary by the 45 s timeout (C2/C9
  amendment, `D4`) rather than by a performance target this code cannot meet.
- **Throughput.** A single Uvicorn worker on 512 MB is the affirmed topology. The
  requirement is that one submission costs one bounded transaction, not that the
  route serves a load it will never see.

## Canonical IDs

The readable aliases above are used throughout the design for legibility. The
intent-wide identifiers are these, and every downstream artifact cites them:

| Canonical | Alias |
|---|---|
| NFR10.1 | NFR-P1 |
| NFR10.2 | NFR-P2 |
| NFR10.3 | NFR-P3 |
| NFR10.4 | NFR-P4 |
| NFR10.5 | NFR-P5 |
| NFR10.6 | NFR-P6 |

## Sources

- NFR3 (5 s p95) from `inception/requirements-analysis/requirements.md`.
- C2's 15 s → 45 s amendment from `functional-design/functional-spec.md` >
  Contract amendments.
- The one-worker, 512 MB topology from `aidlc/spaces/default/memory/team.md` >
  Deployment > Runtime limits.
