# Performance Requirements — u3-team-and-data

**Upstream:** `functional-design/functional-spec.md` (WF7, WF8, Open questions 1),
`functional-design/rules.md` (BR10.6–BR10.11), `functional-design/entities.md`
(RecordsExport), `inception/requirements-analysis/requirements.md` (NFR1, NFR2, NFR3),
`inception/contract-design/contract-summary.md` (C6, C7),
`codekb/AI-Feedback-Intelligence-System/technology-stack.md`,
`aidlc/spaces/default/memory/team.md` (Deployment > Runtime limits we design for).

This Unit carries one real performance question and the functional design says so in
its own words: *"A workspace with 50,000 records produces a file large enough to matter
on a 512 MB instance. Streaming is assumed; whether it must be streamed row-by-row or
buffered is the NFR stage's decision."* It is decided here, with a number, and not
carried again.

The other half of the Unit — deletion — has almost no performance content: it is one
`DELETE` statement whose cost is the cascade's, and the cascade's cost is a schema
question that this file answers in NFR-P5.

| ID | Requirement | Target | Why this number | How it is measured |
|---|---|---|---|---|
| NFR-P1 | The export streams: it materialises one page at a time and never the record set. No single database response this Unit issues carries more than `EXPORT_PAGE_ROWS` (200) records, and the bytes held in memory during an export are bounded by one decoded page plus the chunk being written. | ≤ 200 rows per response; ≤ 4 MB of decoded page at the worst case (200 rows × `MAX_FEEDBACK_TEXT_CHARS` 5,000 characters × 4 bytes per UTF-8 character); independent of how many records the workspace holds | 512 MB is the whole process, on one Uvicorn worker (`team.md` > Runtime limits), and reading a whole workspace at once is the pattern the code already has: `record_page` selects the table with no limit and sorts it in Python (`backend/app/services/dashboard.py:179-180`). How bad that is depends on a setting this code cannot read — PostgREST applies a project-level `max rows` ceiling (1,000 by default on Supabase), so the same line either truncates the screen silently or, where that ceiling is raised, holds the workspace's text in memory. Neither is a shape a **correct** bulk export can adopt, which is why the page size is a requirement and not a tuning knob | **Asserted in CI, no database needed.** A fake-database test seeded with 5,000 records asserts (a) every `select` this module issued asked for at most 200 rows, and (b) `tracemalloc`'s peak across a whole export stays under 32 MB — an 8× margin over the worst-case page, so the assertion fails only when the shape of the code changes, not when a text happens to be long |
| NFR-P2 | The per-page application cost is small next to the round trips | ≤ 25 ms to neutralise and encode one worst-case page (200 rows × 5,000 characters of leader-bearing, quote-bearing, newline-bearing text) | Two database round trips per page cost 40–100 ms. Writing 1 MB of CSV through the stdlib writer is a handful of milliseconds and neutralising is one `startswith` per cell, so 25 ms is about 5× the realistic cost: the target fails on a regression, not on a slow day. It also keeps a 50,000-record export's own CPU under 6.5 s in total | A unit benchmark over a synthetic worst-case page. The wall-clock number is reported, not asserted (CI machines vary); the assertion is a 10× regression guard against the current median |
| NFR-P3 | The whole-file wall clock, warm | 10,000 records ≤ 45 s p95; 50,000 records ≤ 160 s p95 | 250 pages × 2 round trips × ~50 ms ≈ 25 s of network, so 160 s is a 6× allowance for the free instance's latency and for a page that touches a slow disk. NFR3's 5 s is a dashboard figure and does not apply to a download; stating that this number is a *download* target is the honest version of "inherits NFR3" | **Deferred.** No test database, no seeded workspace and no deployed timing harness exist in this repository (u2-public-form's review-01 R-11 established the first). The target is recorded so the ceiling in NFR-SC1 has a stated cost; no run checks it today. When a `SUPABASE_TEST_URL` scratch project exists, this is the test that uses it |
| NFR-P4 | The size refusal costs one count and nothing else | One `count=exact` read of `feedback_records` (a `HEAD`-capable select with `limit 1`), ≤ 300 ms p95 warm, and zero record rows composed, before the 413 leaves | A refusal that first reads 50,000 rows to decide it will refuse them has already paid the cost it is avoiding. The count reads no row body — it is served by the leading column of `idx_feedback_records_workspace_submitted_at` (`backend/database/migrations/001_u1.sql:250-251`) | Two halves. The *shape* is asserted in CI with a counting double: exactly one count query, zero record queries, and — stated as production behaviour — **when the driver reports no count at all (no `Content-Range` came back) the route answers `503`, never streams unbounded**, because a guard whose measurement is unavailable is a guard that has been removed. The *latency* is deferred with NFR-P3 |
| NFR-P5 | Deleting a workspace does not turn into a table scan | ≤ 5 s p95 for a workspace holding 20,000 records, with the cascade indexes of `006_export_and_cascade_indexes.sql` in place | A cascade delete is nine `DELETE … WHERE workspace_id = $1` legs, **plus a lookup per deleted row**. Five of those tables have no index on `workspace_id` (`analysis_results`, `import_run_files`, `theme_mentions`, `recommendations`, `trend_points` — `001_u1.sql:122-245` index `run_id` and `feedback_id`, never `workspace_id`), and `theme_mentions` has no index leading on `feedback_id` either, so deleting 20,000 records means 20,000 sequential scans of the table that grows with records × themes. `analysis_results` is the other big one | **Deferred measurement, and the mechanism named.** The indexes are asserted to exist (a schema test against the scratch database, or `pg_indexes` in a live check); the 5 s is measured on the same seeded workspace as NFR-P3. Correctness never depends on the index — see NFR-RL1 — so a missing 006 slows the delete and cannot make it wrong |

## The export's shape, decided

Row-by-row, page by page, streamed. In order:

1. `assert_role(session, ("owner", "admin"), "export the records")`.
2. One `count=exact` read of the workspace's records. Over `EXPORT_MAX_RECORDS` → `413`
   and stop (NFR-SC1).
3. `last_completed_run(db, session)` — read **once**
   (`backend/app/services/dashboard.py:16-34`), so a run that completes mid-export
   cannot change half the file (NFR-RL6).
4. The header row, then pages of 200 records ordered **`id ASC`**, each page followed
   by one analysis read for exactly those 200 ids, pinned to the run id from step 3.

   **The keyset is `id`, not `submitted_at`** (review-01 R-02). `submitted_at` is not
   unique — two records can share it to the microsecond, and a legacy row can carry a
   NULL — so a cursor over `submitted_at` either skips a page when a
   value ties at its boundary or repeats one when the ordering is not total. `id` is
   the primary key, unique by construction, and stable: paging on it cannot lose or
   duplicate a row on any workspace, however the import wrote the timestamps.
5. The stream ends when a page comes back **empty** — never when one comes back short,
   because a project-level row cap would otherwise truncate the file silently.

The alternative — build the CSV in a string, then send it — is rejected in
`tech-stack-decisions.md` > TS1 with its arithmetic.

## What is deliberately not a performance requirement

- **Cold start.** The free instance's ~30 s wake is the platform's, and NFR3 already
  excludes it from its own measure. An export started on a sleeping instance takes
  ~30 s to first byte and there is nothing this code can do about it except not
  pretend otherwise.
- **Concurrency of exports.** There is no lock and no queue: two people exporting at
  once is two page buffers. The arithmetic is in NFR-SC5, and it is a capacity
  statement rather than a latency one.
- **The report download (FR6.2).** That is U4's document and U4's NFRs; this file's
  ceiling does not apply to it, and says so rather than being cited for it later.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR11.1 | NFR-P1 |
| NFR11.2 | NFR-P2 |
| NFR11.3 | NFR-P3 |
| NFR11.4 | NFR-P4 |
| NFR11.5 | NFR-P5 |

## Sources

- The 512 MB / one-worker / ~30 s wake topology from `aidlc/spaces/default/memory/team.md`
  > Deployment > Runtime limits we design for.
- `MAX_FEEDBACK_TEXT_CHARS` (5,000) from `backend/app/config.py:64`.
- The existing unbounded read and in-Python sort at
  `backend/app/services/dashboard.py:179-180`, and the existing ordering index at
  `backend/database/migrations/001_u1.sql:250-251`.
- The missing cascade indexes, read from the `CREATE TABLE` statements and index list
  in `backend/database/migrations/001_u1.sql`.
- The 200-id budget precedent at `backend/app/services/runs.py:519-526`.
- NFR3 from `inception/requirements-analysis/requirements.md`, cited so the file cannot
  be read as inheriting a 5 s target it does not inherit.
