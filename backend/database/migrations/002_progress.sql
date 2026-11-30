-- ====================================================================
-- U1 progress counters — migration 002
-- Applied by hand in the Supabase SQL editor, after 001_u1.sql.
-- Forward-only and idempotent: every statement is ADD COLUMN IF NOT EXISTS,
-- nothing is dropped and no existing row changes.
--
-- The run panel used to have one number to show — how many files had been read —
-- so the only honest thing it could say during analysis was "working". These
-- three columns give it real work to report: how many records the run will
-- analyse, how many it has finished, and how many files were sent.
--
-- rows_analysed counts records whose classification has completed. The results
-- are still written a batch at a time (ANALYSIS_BATCH_SIZE), so on a run that
-- fails mid-batch the counter can be ahead of the stored results by at most one
-- batch; the run is failed at that point and the dashboard keeps serving the
-- previous completed run, so nothing reports a number as a result.
-- ====================================================================

ALTER TABLE public.import_runs ADD COLUMN IF NOT EXISTS files_total INTEGER NOT NULL DEFAULT 0;
ALTER TABLE public.import_runs ADD COLUMN IF NOT EXISTS rows_total INTEGER NOT NULL DEFAULT 0;
ALTER TABLE public.import_runs ADD COLUMN IF NOT EXISTS rows_analysed INTEGER NOT NULL DEFAULT 0;
