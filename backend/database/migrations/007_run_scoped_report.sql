-- 007: mark the analyses that belong to the upload.
--
-- Each run reuses answers for the whole workspace so a re-run costs nothing and
-- the panel is never blank. That made every run report the same totals. This flag
-- lets the dashboard show only the records the run imported, without reading
-- feedback_records (whose reads are bounded by rule).
--
-- Existing rows default to false and therefore keep the workspace-wide view.

ALTER TABLE public.analysis_results
    ADD COLUMN IF NOT EXISTS imported_by_run BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX IF NOT EXISTS idx_analysis_results_imported
    ON public.analysis_results(run_id, imported_by_run);
