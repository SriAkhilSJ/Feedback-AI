-- ====================================================================
-- U1 walking slice — migration 001
-- Applied by hand in the Supabase SQL editor. Forward-only and idempotent:
-- re-running it is a no-op, and nothing here drops a table or a column.
--
-- Ten tables carry the slice: workspaces, memberships, feedback_records,
-- import_runs, import_run_files, analysis_results, themes, theme_mentions,
-- recommendations, trend_points. Every one carries workspace_id and every
-- workspace-scoped child cascades from its workspace.
--
-- Three of these already existed from the demo schema:
--   * workspaces          gains owner_user_id
--   * feedback_records    gains the slice's columns; legacy original_text is
--                         relaxed to nullable because the slice writes `text`
--   * recommendations     gains the slice's columns; legacy columns are relaxed
--                         to nullable and kept, per the team's rule that a
--                         column is never dropped in the release that stops
--                         writing to it
--
-- State columns are TEXT validated in the application rather than enums, so a
-- new state is a code change and not a migration.
-- ====================================================================

-- 1. WORKSPACES ------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.workspaces (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    description TEXT,
    owner_user_id UUID,
    created_by UUID,
    settings JSONB DEFAULT '{"theme": "light", "allow_public_submissions": true}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

ALTER TABLE public.workspaces ADD COLUMN IF NOT EXISTS owner_user_id UUID;
ALTER TABLE public.workspaces ADD COLUMN IF NOT EXISTS description TEXT;

-- 2. MEMBERSHIPS -----------------------------------------------------
CREATE TABLE IF NOT EXISTS public.memberships (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    user_id UUID NOT NULL,
    role TEXT NOT NULL DEFAULT 'member',
    invited_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    UNIQUE (workspace_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_memberships_user ON public.memberships (user_id);
CREATE INDEX IF NOT EXISTS idx_memberships_workspace ON public.memberships (workspace_id);

-- 3. FEEDBACK_RECORDS ------------------------------------------------
CREATE TABLE IF NOT EXISTS public.feedback_records (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    text TEXT NOT NULL,
    submitted_at TIMESTAMPTZ NOT NULL,
    rating INTEGER,
    customer_name TEXT,
    submitter_name TEXT,
    submitter_email TEXT,
    submitter_address TEXT,
    source TEXT NOT NULL DEFAULT 'csv',
    source_file TEXT,
    source_row INTEGER,
    dedupe_key TEXT NOT NULL,
    date_was_missing BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- The slice's columns, added to the demo table if it is already there.
ALTER TABLE public.feedback_records ADD COLUMN IF NOT EXISTS text TEXT;
ALTER TABLE public.feedback_records ADD COLUMN IF NOT EXISTS submitted_at TIMESTAMPTZ;
ALTER TABLE public.feedback_records ADD COLUMN IF NOT EXISTS customer_name TEXT;
ALTER TABLE public.feedback_records ADD COLUMN IF NOT EXISTS submitter_name TEXT;
ALTER TABLE public.feedback_records ADD COLUMN IF NOT EXISTS submitter_email TEXT;
ALTER TABLE public.feedback_records ADD COLUMN IF NOT EXISTS submitter_address TEXT;
ALTER TABLE public.feedback_records ADD COLUMN IF NOT EXISTS source TEXT;
ALTER TABLE public.feedback_records ADD COLUMN IF NOT EXISTS source_file TEXT;
ALTER TABLE public.feedback_records ADD COLUMN IF NOT EXISTS source_row INTEGER;
ALTER TABLE public.feedback_records ADD COLUMN IF NOT EXISTS dedupe_key TEXT;
ALTER TABLE public.feedback_records ADD COLUMN IF NOT EXISTS date_was_missing BOOLEAN DEFAULT FALSE;

-- Legacy NOT NULL columns the slice no longer writes. Relaxed, never dropped,
-- and guarded because a fresh database never had them in the first place.
DO $$ BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'feedback_records'
          AND column_name = 'original_text'
    ) THEN
        ALTER TABLE public.feedback_records ALTER COLUMN original_text DROP NOT NULL;
    END IF;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS uq_feedback_records_workspace_dedupe
    ON public.feedback_records (workspace_id, dedupe_key);

-- 4. IMPORT_RUNS -----------------------------------------------------
CREATE TABLE IF NOT EXISTS public.import_runs (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    state TEXT NOT NULL DEFAULT 'queued',
    started_at TIMESTAMPTZ NOT NULL,
    heartbeat_at TIMESTAMPTZ NOT NULL,
    finished_at TIMESTAMPTZ,
    files_read INTEGER NOT NULL DEFAULT 0,
    rows_imported INTEGER NOT NULL DEFAULT 0,
    rows_skipped INTEGER NOT NULL DEFAULT 0,
    duplicates_skipped INTEGER NOT NULL DEFAULT 0,
    error_cause TEXT,
    created_by UUID,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_import_runs_workspace_state
    ON public.import_runs (workspace_id, state);

-- 5. IMPORT_RUN_FILES ------------------------------------------------
CREATE TABLE IF NOT EXISTS public.import_run_files (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    run_id TEXT NOT NULL REFERENCES public.import_runs(id) ON DELETE CASCADE,
    file_name TEXT NOT NULL,
    outcome TEXT NOT NULL,
    rows_imported INTEGER NOT NULL DEFAULT 0,
    rows_skipped INTEGER NOT NULL DEFAULT 0,
    reason TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_import_run_files_run ON public.import_run_files (run_id);

-- 6. ANALYSIS_RESULTS ------------------------------------------------
CREATE TABLE IF NOT EXISTS public.analysis_results (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    feedback_id TEXT NOT NULL REFERENCES public.feedback_records(id) ON DELETE CASCADE,
    run_id TEXT NOT NULL REFERENCES public.import_runs(id) ON DELETE CASCADE,
    sentiment TEXT NOT NULL,
    sentiment_score NUMERIC(5, 4) NOT NULL,
    category TEXT NOT NULL,
    category_substituted BOOLEAN NOT NULL DEFAULT FALSE,
    key_phrase TEXT,
    provider TEXT NOT NULL,
    analysed_at TIMESTAMPTZ NOT NULL,
    UNIQUE (run_id, feedback_id)
);

CREATE INDEX IF NOT EXISTS idx_analysis_results_run ON public.analysis_results (run_id);
CREATE INDEX IF NOT EXISTS idx_analysis_results_feedback ON public.analysis_results (feedback_id);

-- 7. THEMES ----------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.themes (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    polarity TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'active',
    mention_count INTEGER NOT NULL DEFAULT 0,
    last_run_mention_count INTEGER NOT NULL DEFAULT 0,
    last_run_id TEXT,
    first_seen_at TIMESTAMPTZ NOT NULL,
    last_seen_at TIMESTAMPTZ NOT NULL,
    UNIQUE (workspace_id, title, polarity, category)
);

-- The index the ranking reads: last-run mentions, highest first.
CREATE INDEX IF NOT EXISTS idx_themes_workspace_mention_count
    ON public.themes (workspace_id, last_run_mention_count DESC);

-- 8. THEME_MENTIONS --------------------------------------------------
CREATE TABLE IF NOT EXISTS public.theme_mentions (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    theme_id TEXT NOT NULL REFERENCES public.themes(id) ON DELETE CASCADE,
    feedback_id TEXT NOT NULL REFERENCES public.feedback_records(id) ON DELETE CASCADE,
    run_id TEXT NOT NULL REFERENCES public.import_runs(id) ON DELETE CASCADE,
    polarity TEXT NOT NULL,
    weight NUMERIC(5, 4) NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    UNIQUE (theme_id, feedback_id, run_id)
);

CREATE INDEX IF NOT EXISTS idx_theme_mentions_run ON public.theme_mentions (run_id);

-- 9. RECOMMENDATIONS -------------------------------------------------
-- The legacy table's `status` is an enum without the slice's values, so the
-- slice's own vocabulary is added before anything writes it. Adding a value is
-- additive: no existing row changes and nothing is dropped.
ALTER TYPE public.recommendation_status_enum ADD VALUE IF NOT EXISTS 'open';
ALTER TYPE public.recommendation_status_enum ADD VALUE IF NOT EXISTS 'dismissed';

CREATE TABLE IF NOT EXISTS public.recommendations (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    theme_id TEXT REFERENCES public.themes(id) ON DELETE CASCADE,
    run_id TEXT REFERENCES public.import_runs(id) ON DELETE CASCADE,
    action TEXT NOT NULL,
    evidence TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

ALTER TABLE public.recommendations ADD COLUMN IF NOT EXISTS theme_id TEXT;
ALTER TABLE public.recommendations ADD COLUMN IF NOT EXISTS run_id TEXT;
ALTER TABLE public.recommendations ADD COLUMN IF NOT EXISTS action TEXT;
ALTER TABLE public.recommendations ADD COLUMN IF NOT EXISTS evidence TEXT;

-- Legacy columns this slice does not write. Relaxed, never dropped, and guarded
-- so a fresh database (where this migration created the table without them)
-- does not fail here.
DO $$
DECLARE
    legacy_column TEXT;
BEGIN
    FOREACH legacy_column IN ARRAY ARRAY['title', 'supporting_evidence', 'suggested_action', 'expected_impact']
    LOOP
        IF EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'recommendations'
              AND column_name = legacy_column
        ) THEN
            EXECUTE format('ALTER TABLE public.recommendations ALTER COLUMN %I DROP NOT NULL', legacy_column);
        END IF;
    END LOOP;
END $$;

CREATE INDEX IF NOT EXISTS idx_recommendations_run ON public.recommendations (run_id);

-- 10. TREND_POINTS ---------------------------------------------------
CREATE TABLE IF NOT EXISTS public.trend_points (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    theme_id TEXT NOT NULL REFERENCES public.themes(id) ON DELETE CASCADE,
    run_id TEXT NOT NULL REFERENCES public.import_runs(id) ON DELETE CASCADE,
    direction TEXT NOT NULL,
    delta_percent NUMERIC(7, 2) NOT NULL DEFAULT 0,
    computed_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_trend_points_run ON public.trend_points (run_id);

-- 11. THE RECORD ORDERING INDEX --------------------------------------
-- The two indexes the plan names are created above (themes) and here
-- (records): the dashboard and the record page both read by submission time.
CREATE INDEX IF NOT EXISTS idx_feedback_records_workspace_submitted_at
    ON public.feedback_records (workspace_id, submitted_at);

-- 12. THE ONE TRANSACTIONAL WRITE (BR7.7) ----------------------------
-- Creating a workspace makes the caller its owner, and the two rows must land
-- together: PostgREST cannot wrap two inserts in one transaction, so the pair
-- happens inside this function, which Postgres runs atomically. Re-running this
-- migration replaces the function and never duplicates anything.
CREATE OR REPLACE FUNCTION public.create_workspace_with_owner(
    p_workspace_id TEXT,
    p_name TEXT,
    p_slug TEXT,
    p_description TEXT,
    p_owner_user_id UUID,
    p_membership_id TEXT
) RETURNS TEXT
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO public.workspaces (id, name, slug, description, owner_user_id)
    VALUES (p_workspace_id, p_name, p_slug, p_description, p_owner_user_id);

    INSERT INTO public.memberships (id, workspace_id, user_id, role)
    VALUES (p_membership_id, p_workspace_id, p_owner_user_id, 'owner');

    RETURN p_workspace_id;
END;
$$;

-- ====================================================================
-- Note on row-level security: these tables are reached only through the
-- service-role key, and the application's single filter (`core/scope.py`) is
-- the fence. No policy is relied on here — a half-configured policy would read
-- as protection without being any.
-- ====================================================================
