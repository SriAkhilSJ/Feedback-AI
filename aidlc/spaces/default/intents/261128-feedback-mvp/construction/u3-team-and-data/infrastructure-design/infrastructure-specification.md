# Infrastructure Specification — u3-team-and-data

**Upstream:** `construction/u3-team-and-data/nfr-design/*` (performance-design, security-design, scalability-design), `construction/u3-team-and-data/functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md` (C6, C7), `aidlc/spaces/default/memory/team.md` (Deployment)

The components this Unit deploys are the ones domain-design's components file names:
the SPA on Vercel, the FastAPI service on Render, and Supabase for Postgres and Auth.
No component is added, and none is removed.

## The short answer

**No new infrastructure.** No service, no bucket, no queue, no job, no environment
variable. This Unit adds **one migration** and two routes on the host that already
runs.

| Layer | Existing | What U3 changes |
|---|---|---|
| Hosting | Render free service, one Uvicorn worker, 512 MB | Nothing |
| Database | Supabase Postgres over PostgREST | **Migration 006**: nine indexes, no table, no column |
| Secrets | Render + Vercel env vars | Nothing |
| Health | `GET /health` | Nothing — this Unit has no configuration to degrade |
| Front end | Vercel SPA | Nothing (U5 owns the buttons) |

## Migration 006 — the only deployment step

`backend/database/migrations/006_export_and_cascade_indexes.sql`, applied by hand in
the Supabase SQL editor after 005, forward-only and idempotent.

```sql
-- the export's order: (workspace_id, id) is the paging key
CREATE INDEX IF NOT EXISTS idx_feedback_records_workspace_id
    ON public.feedback_records (workspace_id, id);

-- the cascade's workspace legs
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

-- the cascade's per-row legs: these fire once per deleted record, and
-- theme_mentions(feedback_id) is the one that turns a delete into a timeout
CREATE INDEX IF NOT EXISTS idx_theme_mentions_feedback
    ON public.theme_mentions (feedback_id);
CREATE INDEX IF NOT EXISTS idx_trend_points_theme
    ON public.trend_points (theme_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_theme
    ON public.recommendations (theme_id);
```

**Why nine and not fewer.** A workspace delete is not one statement's work. Postgres
runs nine `DELETE … WHERE workspace_id = $1` legs and then **one lookup per row it
deletes** for the legs that reference a row rather than a workspace. `theme_mentions`
references `feedback_records(feedback_id)` with `ON DELETE CASCADE` and has no index
leading on `feedback_id` (its indexes lead on `run_id` and `(theme_id, feedback_id,
run_id)`), so deleting 20,000 records means 20,000 sequential scans of a table that
grows with records × themes. An index on `workspace_id` would not have touched that
leg. The three per-row indexes are the difference between a delete that returns and
one that times out on a free instance.

**They do not duplicate 001, and the overlap is stated precisely** (review-01 R-01).
`001_u1.sql` created `idx_feedback_records_workspace_submitted_at
(workspace_id, submitted_at)`, `idx_analysis_results_run (run_id)`,
`idx_analysis_results_feedback (feedback_id)`, `idx_theme_mentions_run (run_id)`,
`idx_trend_points_run (run_id)` and `idx_recommendations_run (run_id)`. Every one
leads on `run_id`, `feedback_id` or `submitted_at` — **none** leads on the column a
cascade looks up for its workspace leg (`workspace_id`) or on the theme id, and none
serves the export's `(workspace_id, id)` order. That is the gap migration 006 fills.

`idx_theme_mentions_feedback` is the one worth arguing about: the existing unique
`(theme_id, feedback_id, run_id)` **does** have `feedback_id` in second position, so
a lookup by `feedback_id` alone cannot use it as a leading column. Postgres would
scan that index rather than the table, which is better than nothing and still one
index leaf per deleted record — the new single-column index removes the guess.

## Capacity

| Resource | Change |
|---|---|
| Render instance | None: the export streams one 200-row page at a time, ≤ ~10 MB over baseline |
| Supabase storage | Nine indexes on tables that already exist; the write cost is borne by import, which happens far less often than the delete this protects |
| Model spend | None — this Unit calls no model |

## Deployment order

1. Apply migration **006** (by hand, SQL editor).
2. Deploy the API.
3. Confirm `/health` is `healthy` (unchanged from U2's rule).
4. Run the deploy check: export a workspace with records and no completed run — it
   must return a file with eight columns and two empty ones, not a `409`.

Step 4 is the one that catches a missing migration only indirectly; what catches the
migration itself is the delete test on a workspace with a few thousand records, which
is slow without the per-row indexes and fast with them.

## Rollback

The routes revert with the commit. The indexes stay — dropping them would only make
the delete slow again, and an index is additive and harmless. No data changes, so no
data rollback exists to get wrong.

## What this Unit does not need, and why it is worth saying

| Thing | Not needed because |
|---|---|
| An object store for the export | the file is streamed, never stored |
| A background job to build reports | the delete is one statement; the export is one request |
| A cache | nothing is read twice |
| A new secret | the routes use the session the API already resolves |
| A CDN | the file is generated per request, not served statically |

## Sources

- The one-worker, 512 MB topology from `aidlc/spaces/default/memory/team.md` > Deployment.
- The cascade's foreign keys from `backend/database/migrations/001_u1.sql`.
- C6 (the cascade is the deletion) and C7 (the routes) from `inception/contract-design/contract-summary.md`.
