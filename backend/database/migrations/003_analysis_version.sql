-- ====================================================================
-- U1 analysis versioning — migration 003
-- Applied by hand in the Supabase SQL editor, after 002_progress.sql.
-- Forward-only and idempotent: one ADD COLUMN IF NOT EXISTS, nothing dropped.
--
-- A stored classification may be reused by a later run so identical text is not
-- paid for twice. That reuse is only sound while the thing that produced the
-- answer is unchanged, and the first version of this build had no way to know
-- that the prompt had been rewritten: every earlier answer would have been
-- copied forward as if the new rule had produced it.
--
-- 0 means "produced before this column existed", so it never matches the current
-- version and is never reused. It is deliberate that the default is 0 rather
-- than 1: an unknown provenance must not be mistaken for a known one.
-- ====================================================================

ALTER TABLE public.analysis_results
    ADD COLUMN IF NOT EXISTS analysis_version INTEGER NOT NULL DEFAULT 0;
