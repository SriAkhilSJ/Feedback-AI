# Technology Stack Decisions — u3-team-and-data

**Upstream:** `functional-design/functional-spec.md` (WF7, WF8, WF9),
`functional-design/rules.md` (BR10.6–BR10.11),
`codekb/AI-Feedback-Intelligence-System/technology-stack.md`,
`aidlc/spaces/default/memory/team.md` (Code Style, Deployment),
`aidlc/spaces/default/memory/project.md` (Mandated).

The stack is fixed — FastAPI on Python 3.11, Supabase Postgres over PostgREST, plain
JSX on Vite. Every decision below either uses what is already installed or says why
nothing new is needed. The interesting ones are the three where the obvious choice is
wrong: buffering the CSV, offset paging, and believing the `DELETE`'s return value.

| ID | Decision | Choice | Alternative rejected | Why |
|---|---|---|---|---|
| TS1 | How the CSV reaches the browser | `StreamingResponse` over a page generator: read 200 records → read their analysis → neutralise → encode → yield, repeat | Building the file in an `io.StringIO` and returning a `Response`; or writing it to storage and returning a link | Arithmetic, not taste: 50,000 records × 5,000 characters × 4 bytes is up to **1 GB** in the worst case, and 1 KB/row is still 50 MB, on a 512 MB worker with one Uvicorn. A stored file needs a bucket the stack does not have and contradicts `entities.md` ("a stored export" is deliberately not created) |
| TS2 | Page size | `EXPORT_PAGE_ROWS = 200` records per page, and the analysis lookup uses the same 200 ids in one `in_` filter | 1,000 (fewer round trips); 5,000 (fewest) | 200 is not invented here: `_prior_results` already refuses to put more than 200 ids in an `in_` list because "the query string has a length limit that a few thousand ids would exceed" (`backend/app/services/runs.py:519-526`). The same URL budget applies to a GET with `.in_("feedback_id", […])`, so the page size is chosen by the thing that would otherwise break silently |
| TS3 | How pages advance | Keyset pagination on a **total** order: `ORDER BY id ASC`, each page filtered to rows strictly after the last row of the previous one | `OFFSET`/`.range()` paging | OFFSET re-walks every skipped entry: page 250 of a 50,000-record export would discard 49,800 index entries per page, about 6.3 M walks in total. Keyset makes every page cost the same and makes the export O(n) instead of O(n²). **The hazard is named so it is not discovered in production:** the cursor is a record id, a hex string: no comma, no parenthesis, no timezone offset, so the PostgREST `or=(…)` grammar cannot be broken by it. If that filter cannot be expressed reliably, the documented fallback is OFFSET paging, which is correct but costs the walks above — a decision for the implementation to make with the test in hand, not a silent change |
| TS4 | The CSV writer | The `csv` module from the standard library: `csv.writer(buffer, lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)`, one buffer per page, encoded as UTF-8 | Joining strings with commas; `pandas.DataFrame.to_csv` | A feedback `text` contains commas, quotes and newlines every day; hand-joining corrupts the file the first time one appears. `pandas` is installed but builds the whole frame in memory — the exact cost TS1 exists to avoid. **The BOM has one trap and it is recorded here:** write the `\ufeff` **once** at the head of the first chunk, not by encoding every page as `utf-8-sig`, which would put a BOM in the middle of the file at every page boundary |
| TS5 | Where neutralisation lives | Move `FORMULA_LEADERS` and `neutralise_for_export` from `backend/app/services/public_form.py:37,148-150` into a new `app/core/csv_safety.py` (stdlib only), and re-export them from `services/public_form.py` so U2's call sites and tests are untouched. The export imports the core module; every string cell goes through it at write time | Duplicating the constant in the export module; neutralising at intake | One definition of "what a spreadsheet executes" is the only version that cannot drift from U2's intake rule. Neutralising at intake is rejected because it would change the text the analysis reads — the split U2's review-01 R-10 settled: store raw, neutralise at the export |
| TS6 | The schema | `backend/database/migrations/006_export_and_cascade_indexes.sql`: nine indexes — five `workspace_id` indexes for the workspace cascade legs (`analysis_results`, `import_run_files`, `theme_mentions`, `recommendations`, `trend_points`), three parent-key indexes for the cascades that fire **once per deleted record** (`theme_mentions(feedback_id)` above all, then `trend_points(theme_id)` and `recommendations(theme_id)`), and `idx_feedback_records_workspace_id (workspace_id, id)` for the export's order. Additive, idempotent (`IF NOT EXISTS`), forward-only, no data change, no column dropped — team.md's database rule exactly | Ship without them and accept sequential scans | A cascade delete is not one statement's worth of work. Postgres runs nine `DELETE … WHERE workspace_id = $1` legs, **and then a further lookup for every row it deletes**: `theme_mentions` references `feedback_records(feedback_id)` with `ON DELETE CASCADE` and has no index leading on `feedback_id` (`001_u1.sql:176-188`: `run_id` and `(theme_id, feedback_id, run_id)`), so deleting 20,000 records means 20,000 sequential scans of the table that grows with records × themes. That is the leg that turns a delete into a timeout on a free instance, and an index on `workspace_id` would not have touched it |
| TS7 | How the delete learns whether the workspace was there | Load the workspace by id inside the session first (needed for the slug confirmation anyway), then delete, then answer `204` unconditionally on success | Reading `response.data` from the `DELETE` | `postgrest-py` returns rows only because `ReturnMethod.representation` is its **default** (`backend/venv/…/postgrest/_sync/request_builder.py:448-465`, 2.33.0). `RetryingClient` can re-send that delete after the server committed (`backend/app/core/db_retry.py:27-47`), and the retry returns no rows — so today's route answers `404` for a delete that worked. `requirements.txt` pins `supabase>=2.3.0` with no upper bound, so the default is not a promise. The pre-read is a fact this Unit controls |
| TS8 | Dependencies | **None added.** `csv`, `io` and `datetime` are stdlib; the streaming, the error envelope, the scope helpers and the redactor all exist | `openpyxl`/`xlsxwriter` (an .xlsx instead of a CSV); a CSV-safety package | FR7.1 asks for a CSV, and both names would add a version to pin for a file whose whole value is that any tool opens it. `openpyxl` is already a dependency for the *report*, which is U4's |
| TS9 | Configuration surface | `EXPORT_PAGE_ROWS` (200) and `EXPORT_MAX_RECORDS` (50000) in `backend/app/config.py`, beside the other named thresholds (`run stall window`, `ANALYSIS_BATCH_SIZE`, `FEEDBACK_PAGE_SIZE_MAX`), both with working defaults | Hard-coded constants; a required setting | The ceiling is a product decision that may move per customer, and a hard-coded one is a redeploy. Both have defaults, so a missing environment variable cannot make the route dead — the failure mode U2's salt had to guard against (NFR10.38) |
| TS10 | The refusal's shape | A new `413` with code `export_too_large`, `field: "records"`, on the existing `AppError` envelope (`backend/app/core/errors.py:22-74`) via a `too_large(...)` helper beside `invalid_input` | `422 invalid_input`; `409 conflict`; `403` | Nothing the caller sent is invalid — the size is a property of their data and the response they asked for, which is what `413` means. `409` would say the workspace is in the wrong state, and it is not. `AppError` already carries a `field` and the handler already renders `{detail: {code, message, field}}`, so the cost is one function |

## What this Unit adds to `requirements.txt`

Nothing. The export is the standard library plus the client that is already installed;
the delete is one statement. That is the point of the decisions above: this Unit
adds a route, a module and an index file, not a service.

## The migration, in full

```sql
-- 006_export_and_cascade_indexes.sql — applied by hand, after 005. Idempotent.
-- Every statement is an index on a column that already exists. No table, column or
-- row changes, so re-running this file is a no-op and reverting it loses only speed.
--
-- Two kinds of leg, and both are needed: Postgres runs one DELETE per referencing
-- table for the workspace, then one lookup per deleted parent row for everything
-- that references that parent.
CREATE INDEX IF NOT EXISTS idx_analysis_results_workspace
    ON public.analysis_results (workspace_id);
CREATE INDEX IF NOT EXISTS idx_import_run_files_workspace
    ON public.import_run_files (workspace_id);
CREATE INDEX IF NOT EXISTS idx_theme_mentions_workspace
    ON public.theme_mentions (workspace_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_workspace
    ON public.recommendations (workspace_id);
CREATE INDEX IF NOT EXISTS idx_trend_points_workspace
    ON public.trend_points (workspace_id);
-- The per-record legs: each deleted feedback_records row looks these up.
CREATE INDEX IF NOT EXISTS idx_theme_mentions_feedback
    ON public.theme_mentions (feedback_id);
CREATE INDEX IF NOT EXISTS idx_trend_points_theme
    ON public.trend_points (theme_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_theme
    ON public.recommendations (theme_id);
-- The export's total order, so a page boundary is an index seek rather than a sort.
CREATE INDEX IF NOT EXISTS idx_feedback_records_workspace_id
    ON public.feedback_records (workspace_id, id);
```

`idx_feedback_records_workspace_submitted_at` (`001_u1.sql:250-251`) is left in place:
the new composite covers it as a prefix, and dropping an index is a change this Unit has
no reason to make in the same release that adds one.

## Cost of the stack as chosen

| Line | Cost |
|---|---|
| Nine indexes | A few MB on a table set measured in tens of thousands of rows; write cost on insert, which the import already pays per batch |
| One extra count per export | One index-only read |
| Streaming through `StreamingResponse` | No memory worth naming; one worker, so an export is one of the worker's concurrent requests — stated in NFR-SC5 |
| New external services | **None** |
| New dependencies | **None** |

## The version this Unit depends on, flagged

TS7 removes this Unit's dependence on `postgrest-py`'s `returning` default, but the
default still decides what `scoped_delete_where` (`backend/app/core/scope.py:209-225`)
returns, and that return value is used as a count. Nothing in this Unit reads it, so
nothing here breaks if it changes — and the observation is recorded rather than fixed,
because fixing it is U1's file.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR11.37 | TS1 |
| NFR11.38 | TS2 |
| NFR11.39 | TS3 |
| NFR11.40 | TS4 |
| NFR11.41 | TS5 |
| NFR11.42 | TS6 |
| NFR11.43 | TS7 |
| NFR11.44 | TS8 |
| NFR11.45 | TS9 |
| NFR11.46 | TS10 |

## Sources

- The stack from `codekb/AI-Feedback-Intelligence-System/technology-stack.md`.
- Additive, idempotent, hand-applied schema changes and no new linter in v1, from
  `aidlc/spaces/default/memory/team.md` > Deployment > Database changes; the 80%
  whole-repository coverage floor from `project.md` > Mandated.
- `_prior_results`' 200-id budget at `backend/app/services/runs.py:519-526`; the CSV
  trap in `csv`'s `lineterminator` from the standard library; `postgrest-py` 2.33.0 as
  installed in `backend/venv`.
- `supabase>=2.3.0` and no other change to `backend/requirements.txt`.
- The `AppError` envelope at `backend/app/core/errors.py:22-74`.
