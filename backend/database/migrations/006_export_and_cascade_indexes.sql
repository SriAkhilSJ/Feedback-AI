-- ====================================================================
-- U3 exports and cascades — migration 006
-- Applied by hand in the Supabase SQL editor, after 005.
-- Forward-only and idempotent: CREATE INDEX IF NOT EXISTS only, no table,
-- no column, no data change.
--
-- A workspace delete is not one statement's work. Postgres runs the
-- workspace_id legs of the cascade and then ONE LOOKUP PER DELETED ROW for the
-- legs that reference a row rather than a workspace. 001_u1.sql indexed the
-- run_id legs; it indexed none of these.
--
-- What 001 already had, and this file therefore does not repeat:
--   idx_feedback_records_workspace_submitted_at (workspace_id, submitted_at)
--   idx_analysis_results_run (run_id), idx_analysis_results_feedback (feedback_id)
--   idx_theme_mentions_run (run_id), UNIQUE (theme_id, feedback_id, run_id)
--   idx_trend_points_run (run_id), idx_recommendations_run (run_id)
-- ====================================================================

-- 1. THE EXPORT'S ORDER -----------------------------------------------
-- Keyset paging is on the primary key, not the date: submitted_at is nullable and
-- Postgres sorts NULLs first in DESC, which would silently truncate the file.
CREATE INDEX IF NOT EXISTS idx_feedback_records_workspace_id
    ON public.feedback_records (workspace_id, id);

-- 2. THE CASCADE'S WORKSPACE LEGS -------------------------------------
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

-- 3. THE CASCADE'S PER-ROW LEGS ---------------------------------------
-- These fire once for every deleted record. idx_theme_mentions_feedback is the
-- one that turns a delete of 20,000 records into a timeout without it: the
-- existing unique (theme_id, feedback_id, run_id) cannot lead on feedback_id.
CREATE INDEX IF NOT EXISTS idx_theme_mentions_feedback
    ON public.theme_mentions (feedback_id);
CREATE INDEX IF NOT EXISTS idx_trend_points_theme
    ON public.trend_points (theme_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_theme
    ON public.recommendations (theme_id);

-- 4. THE PROOF --------------------------------------------------------
-- A timing test shows a delete is fast; only this shows the index exists.
-- select indexname from pg_indexes where schemaname = 'public'
--   and indexname like 'idx_%' and indexname in (
--     'idx_feedback_records_workspace_id','idx_analysis_results_workspace',
--     'idx_import_run_files_workspace','idx_theme_mentions_workspace',
--     'idx_recommendations_workspace','idx_trend_points_workspace',
--     'idx_theme_mentions_feedback','idx_trend_points_theme',
--     'idx_recommendations_theme');
