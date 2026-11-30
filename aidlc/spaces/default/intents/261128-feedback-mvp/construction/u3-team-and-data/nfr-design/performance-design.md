# Performance Design — u3-team-and-data

Requirements: NFR11.1–NFR11.5 (`../nfr-requirements/performance-requirements.md`), the flows in `../functional-design/functional-spec.md` (WF7, WF8), and C6/C7 from `inception/contract-design/contract-summary.md`.

The flows this design serves are the two in functional-spec: the export (WF7) and
the deletion (WF8).

The export is the only thing here that can be slow, and the ceiling is memory, not
CPU: 512 MB on one free instance.

## The stream, end to end

```
1. resolve session → workspace_id
2. assert_role(owner, admin)            ← before any read
3. run = dashboard.last_completed_run(db, session)   ← read ONCE; a row or None
   run_id = run["id"] if run else None
4. write BOM + header
5. cursor = None
   loop:
       page = records(workspace, after=cursor, limit=200, order=id ASC)
       if page is empty: break                        ← the ONLY end condition
       analyses = analysis_results(run_id, page ids) if run_id else {}
       for record in page: write 8 columns, neutralise
       cursor = page[-1].id
6. end
```

**200 rows a page**, and the analysis read is one `IN (...)` for exactly those 200
ids — not one query per record. At 50,000 records that is 250 pages and 250 analysis
reads, regardless of how many themes exist.

## Why `id ASC` and not the date

`submitted_at` is nullable on `feedback_records` (migration 001 added the column
without `NOT NULL` and without a backfill), and Postgres sorts NULLs first in a
`DESC` order. A cursor taken from a row whose date is NULL becomes NULL, the next
page's filter compares against NULL, matches nothing, returns an empty page — and an
empty page is this design's clean end. The file would be silently truncated and
logged as a success.

`id` is the primary key: non-null, unique, and stable. Paging on it cannot skip a
row or repeat one. The export is a file for reading, not a feed; newest-first is a
screen's concern, not a CSV's.

## The index, and the one migration

```sql
CREATE INDEX IF NOT EXISTS idx_feedback_records_workspace_id
    ON public.feedback_records (workspace_id, id);
```

Migration 006 also carries eight more indexes — five `workspace_id` legs and three
parent-key legs — because the **delete** is the other slow operation:

| Leg | Cost without an index |
|---|---|
| `theme_mentions(feedback_id)` | one lookup per deleted record: 20,000 records means 20,000 sequential scans of a table that grows with records × themes |
| `trend_points(theme_id)`, `recommendations(theme_id)` | the same shape, smaller |
| `analysis_results`, `import_run_files`, `theme_mentions`, `recommendations`, `trend_points` by `workspace_id` | a full scan each on the cascade |

That is the difference between a delete that returns and one that times out on a free
instance.

## Memory arithmetic

| Part | Worst case |
|---|---|
| One page of 200 records | 200 × (5,000-char text × 4 bytes + name 320 × 4 + ids and dates) ≈ **4 MB** |
| The analysis read for that page | 200 × ~200 bytes ≈ 40 KB |
| The CSV buffer between writes | one chunk, flushed per page |
| **Peak over the baseline process** | **under 10 MB** |

The stream never holds the file: each page is written and released. That is why the
ceiling is a *product* decision (50,000 records, `413` past it) rather than a memory
one.

## What is not optimised, and why

| Temptation | Why not |
|---|---|
| A second, wider index just for the export | `(workspace_id, id)` is the primary key order; a covering index would double the write cost of every import for a read that happens rarely |
| Parallel page fetching | one worker; concurrency here would multiply memory, not speed |
| Caching the export | it is a point-in-time document; a cache would serve a stale file with a fresh filename |
| Streaming the analysis with a join | PostgREST cannot join; two reads per page is the shape the stack supports |
