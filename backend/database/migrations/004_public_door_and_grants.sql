-- ====================================================================
-- U2 preparation + a live grant fix — migration 004
-- Applied by hand in the Supabase SQL editor, after 003_analysis_version.sql.
-- Forward-only and idempotent.
--
-- Two things:
--
-- 1. A SECURITY FIX for a function this product already ships.
--    `create_workspace_with_owner` (001_u1.sql) is SECURITY INVOKER and carries
--    no REVOKE, so Postgres granted EXECUTE to PUBLIC on creation. Anyone
--    holding the publishable key — which is shipped inside the browser bundle —
--    can call it at /rest/v1/rpc/create_workspace_with_owner and create a
--    workspace and an owner membership in this project. This migration revokes
--    that grant. The API calls the function with the service-role key, whose
--    privileges are its own grants, not PUBLIC's, so the application path is
--    unaffected.
--
-- 2. The door U2 needs, created closed.
--    `settings.allow_public_submissions` defaults to true on every row created
--    so far, which would expose each workspace the moment a public route exists.
--    This migration makes the default false and turns the flag off on existing
--    rows. Opening the door becomes an explicit act by an owner.
-- ====================================================================

-- 1. The grant fix -----------------------------------------------------
REVOKE EXECUTE ON FUNCTION public.create_workspace_with_owner(TEXT, TEXT, TEXT, TEXT, UUID, TEXT)
    FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.create_workspace_with_owner(TEXT, TEXT, TEXT, TEXT, UUID, TEXT)
    TO service_role;

-- 2. The door, closed ------------------------------------------------
ALTER TABLE public.workspaces
    ALTER COLUMN settings SET DEFAULT '{"theme": "light", "allow_public_submissions": false}'::jsonb;

UPDATE public.workspaces
SET settings = jsonb_set(
        COALESCE(settings, '{}'::jsonb),
        '{allow_public_submissions}',
        'false'::jsonb,
        true
    )
WHERE COALESCE((settings ->> 'allow_public_submissions')::boolean, true) IS NOT FALSE;
