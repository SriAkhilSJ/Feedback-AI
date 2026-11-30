# Scalability Requirements — u3-team-and-data

**Upstream:** `functional-design/functional-spec.md` (WF7, Open questions 1),
`functional-design/rules.md` (BR10.7, BR10.10), `functional-design/entities.md`
(RecordsExport, WorkspaceDeletion), `inception/requirements-analysis/requirements.md`
(NFR2), `inception/contract-design/contract-summary.md` (C6),
`codekb/AI-Feedback-Intelligence-System/technology-stack.md`,
`aidlc/spaces/default/memory/team.md` (Deployment > Runtime limits we design for).

"Scalable" here does not mean "handles a crowd". It means: **the cost of one call is a
function of a number this code chooses, not of how much data a customer happens to
have.** For the export that number is 200 rows per page; the ceiling below is what
turns "as many as you have" into "as many as we agreed", and the refusal is the part
that makes the agreement mean something.

| ID | Requirement | Target | Bounds |
|---|---|---|---|
| NFR-SC1 | **The export's ceiling is 50,000 records, and past it the API refuses rather than starting.** Over `EXPORT_MAX_RECORDS` (default 50,000) the route answers `413` with code `export_too_large`, a message naming both the count and the limit, `field: "records"`, and **no bytes of CSV** — it never begins a stream it cannot finish, and it never writes a truncated file that looks whole | 50,000 records: 250 pages, 500 round trips, a file of roughly 50 MB at a 1 KB average row, and a resident cost that does not move (NFR-SC2) | This is one failure path the functional spec does not list, added deliberately and recorded as an amendment in `traceability.json` (`A1`). The alternative — accept any size and hope — is the one design that fails *after* the browser has a file it will trust |
| NFR-SC2 | Memory is constant in the size of the workspace | Peak resident for an export is one decoded page plus the chunk being written: ≤ 4 MB worst case, the same at 200 records as at 50,000 | The ceiling is not what protects memory; the page is. The ceiling exists for wall-clock and proxy patience (NFR-P3), and saying which one protects what is the difference between a bound and a hope |
| NFR-SC3 | The pre-flight count is bounded by index entries, not by data volume | One `count=exact` read with `limit 1`: no row body, no `text`, no analysis; on the leading column of `idx_feedback_records_workspace_submitted_at` | A count that reads rows would cost the workspace's whole text size before the refusal runs — the opposite of a cheap guard |
| NFR-SC4 | A large workspace's delete touches its own rows and no one else's | Every leg is an index scan: nine `workspace_id` legs and the per-record legs through `theme_mentions(feedback_id)`, `trend_points(theme_id)` and `recommendations(theme_id)` (migration `006_export_and_cascade_indexes.sql`). Deleting a 20,000-record workspace reads that workspace's index entries rather than every workspace's rows | Postgres runs the cascade as nine `DELETE … WHERE workspace_id = $1` statements, **then a lookup for every row it deletes**: `theme_mentions` references `feedback_records(feedback_id)` with `ON DELETE CASCADE` and has no index leading on `feedback_id`, so a 20,000-record delete is 20,000 sequential scans of a table that grows with records × themes. Five of the referencing tables also carry no `workspace_id` index. Without 006 each leg scans a shared table — another tenant's rows read to serve this tenant's delete, under a lock the whole free-tier database shares |
| NFR-SC5 | Concurrent exports are counted, not queued | No lock, no queue, no job. Two owners exporting at once is two page buffers (≤ 8 MB) and two streams; three is 12 MB. The free instance's single worker serves them, and the risk accepted is that they slow each other rather than fail | The alternative — a per-workspace export lock — turns a read into a contended resource and introduces a stale-lock failure mode this Unit would then have to design a recovery for. A read of your own data has no reason to queue behind another read of someone else's |
| NFR-SC6 | Growth past the ceiling is named, not absorbed | Above 50,000 records per export the answer in v1 is the refusal; the two shapes that would raise it are a date-range filter on the export (`?from=&to=`) and a stored job with a download link. Both are **deferred by name**, with the reason: the first needs a UI this Unit does not own (U5), the second needs a store the stack does not have and contradicts `entities.md` > "A stored export" is not created | A ceiling is only acceptable when the way past it is written down. The default is a config value, so raising it for one customer is a deliberate act with a stated cost rather than a code change nobody reviewed |

## What grows with what

| Object | Grows with | Removed by |
|---|---|---|
| `feedback_records` | Every imported or submitted record, forever | A workspace delete (cascade) |
| `analysis_results` | Runs × records | A workspace delete (cascade); a run's own rows are upserted, never appended twice for the same `(run_id, feedback_id)` |
| The export's file size | The workspace's record count and text lengths | Nothing — it is the person's download, and the ceiling bounds it |
| The export's memory | Nothing. One page | — |
| `public_submission_events` | The last hour of public traffic anywhere | U2's global sweep (NFR10.22, NFR-SC1) |
| Anything this Unit stores | **Nothing.** The CSV is composed per request and streamed; deletion stores no tombstone, no event and no audit row (C6) | — |

The last row is the point of the table: this Unit adds no storage, so it adds no growth
curve, no retention question and no cleanup job. The one thing it *does* leave behind is
the row it deletes — and NFR-RL1 explains why that deletion cannot leave a piece of it.

## The refusal, in full

| Condition | Answer | What the person sees | What the log says |
|---|---|---|---|
| 0 records | `200`, header row only | a file with one line | `outcome=streamed rows=0` |
| 1 – 50,000 records | `200`, the stream | the file | `outcome=streamed rows=N bytes=M ms=T` |
| over 50,000 | `413`, `export_too_large`, `field: "records"` | "This workspace holds 61,204 records and one export is limited to 50,000. Export is not available at this size yet." | `outcome=refused reason=too_large records=61204 limit=50000` |
| the count could not be read | `503`, `database_unavailable` | "The export could not be prepared. Try again." | `outcome=failed reason=count` |

The count failing must refuse, not proceed: a guard whose measurement is unavailable is
a guard that has been removed, and the stream it would have let through is the one that
runs past the ceiling. That rule is stated here and asserted in NFR-P4.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR11.18 | NFR-SC1 |
| NFR11.19 | NFR-SC2 |
| NFR11.20 | NFR-SC3 |
| NFR11.21 | NFR-SC4 |
| NFR11.22 | NFR-SC5 |
| NFR11.23 | NFR-SC6 |

## Sources

- FR7.1 and FR7.2 from `inception/requirements-analysis/requirements.md`; the ceiling
  question from `functional-design/functional-spec.md` > Open questions 1.
- The cascade mechanism and "no event, no compensating delete" from
  `inception/contract-design/contract-summary.md` > C6.
- "A stored export" is not created, from `functional-design/entities.md` > What this
  Unit deliberately does not create.
- The missing `workspace_id` indexes, read from the `CREATE TABLE` and `CREATE INDEX`
  statements in `backend/database/migrations/001_u1.sql`.
- The 512 MB / one-worker topology from `aidlc/spaces/default/memory/team.md`.
- U2's global sweep as the reason the ledger table has a bound at all: NFR10.22
  (NFR-SC1 of `u2-public-form`) and NFR10.34 (NFR-RL8 there).
