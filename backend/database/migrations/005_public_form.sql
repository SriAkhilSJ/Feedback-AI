-- ====================================================================
-- U2 public feedback form — migration 005
-- Applied by hand in the Supabase SQL editor, after 004.
-- Forward-only and idempotent.
--
-- One table, three indexes, two functions. The table is the metering ledger: one
-- row per request, 'request' or 'admitted'. The functions are the only way this
-- Unit writes, so the count and the inserts cannot be separated by a concurrent
-- request — which is the whole content of BR9.4.
--
-- Both functions are SECURITY INVOKER on purpose: a DEFINER function would let
-- the caller supply their own caller hash and limit through the arguments, and
-- every control in the design would become advisory. Both are revoked from
-- PUBLIC/anon/authenticated and granted to service_role only. The default
-- Postgres grant to PUBLIC is exactly what left create_workspace_with_owner
-- callable with the publishable key until 004 revoked it.
-- ====================================================================

-- 1. THE LEDGER -------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.public_submission_events (
    id TEXT PRIMARY KEY,
    -- SET NULL, not CASCADE: deleting a workspace must not hand its callers
    -- their slots back, so the evidence outlives the workspace
    workspace_id TEXT REFERENCES public.workspaces(id) ON DELETE SET NULL,
    caller_hash TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('request', 'admitted')),
    message_key TEXT,
    accepted_at TIMESTAMPTZ NOT NULL
);

-- the admitted window count and the repeat check
CREATE INDEX IF NOT EXISTS idx_public_events_window
    ON public.public_submission_events (workspace_id, caller_hash, accepted_at DESC);
-- the probe budget, which counts a caller across every workspace
CREATE INDEX IF NOT EXISTS idx_public_events_caller
    ON public.public_submission_events (caller_hash, accepted_at DESC);
-- the global sweep, whose only predicate is the clock
CREATE INDEX IF NOT EXISTS idx_public_events_expiry
    ON public.public_submission_events (accepted_at);

ALTER TABLE public.public_submission_events ENABLE ROW LEVEL SECURITY;
-- no policy on purpose: every role but service_role is denied

-- 2. THE METERED GATE, ON EVERY REQUEST -------------------------------
-- DROP first: CREATE OR REPLACE cannot change a return type, so re-applying an
-- edited version of this file would fail on the OUT parameters alone.
DROP FUNCTION IF EXISTS public.public_request_gate(TEXT, TEXT, TIMESTAMPTZ, INTEGER, TEXT);

CREATE OR REPLACE FUNCTION public.public_request_gate(
    p_caller_hash TEXT,
    p_workspace_id TEXT,
    p_now TIMESTAMPTZ,
    p_probe_limit INTEGER,
    p_event_id TEXT
)
RETURNS TABLE (decision TEXT, wait_seconds INTEGER)
LANGUAGE plpgsql
SECURITY INVOKER
AS $$
DECLARE
    v_count INTEGER;
    v_oldest TIMESTAMPTZ;
BEGIN
    -- per caller only: two callers never wait on each other
    PERFORM pg_advisory_xact_lock(hashtext('public-gate'), hashtext(p_caller_hash));

    -- the sweep runs on every request, refused or not, with no workspace
    -- predicate: the door ships closed, so probes are the steady state
    DELETE FROM public.public_submission_events
     WHERE accepted_at < p_now - interval '1 hour';

    SELECT count(*) INTO v_count
      FROM public.public_submission_events
     WHERE caller_hash = p_caller_hash
       AND accepted_at >= p_now - interval '1 hour';

    IF v_count >= p_probe_limit THEN
        SELECT accepted_at INTO v_oldest
          FROM public.public_submission_events
         WHERE caller_hash = p_caller_hash
           AND accepted_at >= p_now - interval '1 hour'
         ORDER BY accepted_at ASC
         OFFSET (v_count - p_probe_limit) LIMIT 1;
        RETURN QUERY SELECT 'over_budget'::TEXT,
            ceil(extract(epoch FROM (v_oldest + interval '1 hour' - p_now)))::int;
        RETURN;
    END IF;

    INSERT INTO public.public_submission_events
        (id, workspace_id, caller_hash, outcome, message_key, accepted_at)
    VALUES (p_event_id, p_workspace_id, p_caller_hash, 'request', NULL, p_now);

    RETURN QUERY SELECT 'ok'::TEXT, 0;
END;
$$;

-- 3. THE ADMISSION, ONLY AFTER VALIDATION -----------------------------
DROP FUNCTION IF EXISTS public.public_submission_attempt(
    TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, INTEGER, TEXT, TEXT, TEXT, TIMESTAMPTZ, INTEGER);

CREATE OR REPLACE FUNCTION public.public_submission_attempt(
    p_workspace_id TEXT,
    p_caller_hash TEXT,
    p_message_key TEXT,
    p_message TEXT,
    p_name TEXT,
    p_email TEXT,
    p_rating INTEGER,
    p_record_id TEXT,
    p_dedupe_key TEXT,
    p_event_id TEXT,
    p_now TIMESTAMPTZ,
    p_limit INTEGER
)
RETURNS TABLE (decision TEXT, wait_seconds INTEGER)
LANGUAGE plpgsql
SECURITY INVOKER
AS $$
DECLARE
    v_count INTEGER;
    v_free_at TIMESTAMPTZ;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtext(p_workspace_id), hashtext(p_caller_hash));

    -- repeat first: a visitor whose response was lost must not be told to wait
    -- an hour for a record that already exists
    IF EXISTS (
        SELECT 1 FROM public.public_submission_events
         WHERE workspace_id = p_workspace_id
           AND caller_hash = p_caller_hash
           AND message_key = p_message_key
           AND accepted_at >= p_now - interval '1 hour'
    ) THEN
        RETURN QUERY SELECT 'repeat'::TEXT, 0;
        RETURN;
    END IF;

    -- the gate's own 'request' rows are not admissions
    SELECT count(*) INTO v_count
      FROM public.public_submission_events
     WHERE workspace_id = p_workspace_id
       AND caller_hash = p_caller_hash
       AND outcome = 'admitted'
       AND accepted_at >= p_now - interval '1 hour';

    IF v_count >= p_limit THEN
        -- the event whose expiry drops the count BELOW the limit
        SELECT accepted_at INTO v_free_at
          FROM public.public_submission_events
         WHERE workspace_id = p_workspace_id
           AND caller_hash = p_caller_hash
           AND outcome = 'admitted'
           AND accepted_at >= p_now - interval '1 hour'
         ORDER BY accepted_at ASC
         OFFSET (v_count - p_limit) LIMIT 1;
        RETURN QUERY SELECT 'rate_limited'::TEXT,
            ceil(extract(epoch FROM (v_free_at + interval '1 hour' - p_now)))::int;
        RETURN;
    END IF;

    INSERT INTO public.feedback_records
        (id, workspace_id, text, submitted_at, rating, customer_name,
         submitter_email, source, source_file, source_row, dedupe_key,
         date_was_missing, created_at)
    VALUES
        (p_record_id, p_workspace_id, p_message, p_now, p_rating, p_name,
         p_email, 'public', NULL, NULL, p_dedupe_key,
         false, p_now);

    INSERT INTO public.public_submission_events
        (id, workspace_id, caller_hash, outcome, message_key, accepted_at)
    VALUES (p_event_id, p_workspace_id, p_caller_hash, 'admitted', p_message_key, p_now);

    RETURN QUERY SELECT 'stored'::TEXT, 0;
END;
$$;

-- 4. THE GRANTS ------------------------------------------------------
REVOKE EXECUTE ON FUNCTION public.public_request_gate(TEXT, TEXT, TIMESTAMPTZ, INTEGER, TEXT)
    FROM PUBLIC, anon, authenticated;

REVOKE EXECUTE ON FUNCTION public.public_submission_attempt(
    TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, INTEGER, TEXT, TEXT, TEXT, TIMESTAMPTZ, INTEGER)
    FROM PUBLIC, anon, authenticated;

GRANT EXECUTE ON FUNCTION public.public_request_gate(TEXT, TEXT, TIMESTAMPTZ, INTEGER, TEXT)
    TO service_role;

GRANT EXECUTE ON FUNCTION public.public_submission_attempt(
    TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, INTEGER, TEXT, TEXT, TEXT, TIMESTAMPTZ, INTEGER)
    TO service_role;
