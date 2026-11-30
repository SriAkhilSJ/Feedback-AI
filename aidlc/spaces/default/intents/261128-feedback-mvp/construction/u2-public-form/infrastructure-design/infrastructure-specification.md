# Infrastructure Specification — u2-public-form

**Upstream:** `nfr-design/*` (security-design.md, reliability-design.md, scalability-design.md, observability-design.md), `functional-design/functional-spec.md`, `inception/domain-design/components.md`, `inception/contract-design/contract-summary.md`

## The short answer

**This Unit adds no infrastructure.** No new service, no new host, no new queue, no
new bucket. It adds one Postgres table, one Postgres function, two environment
variables and one `/health` field to the stack the team already runs. Everything
below is what has to be true of that existing stack for the route to work.

| Layer | Existing | What U2 changes |
|---|---|---|
| Hosting | Render free web service, `render.yaml`, one Uvicorn worker, 512 MB | Nothing to the service; two variables added to the Blueprint |
| Database | Supabase Postgres, reached over PostgREST | Migration 005: **one table, three indexes, two functions** |
| Front end | Vercel SPA from `frontend/` | Nothing (U5 renders the page) |
| Secrets | Render + Vercel environment variables | Two new variables, listed below |
| Health | `GET /health` | One new `public_form` block; `status` degrades when a required setting is missing, and **`/health` must answer 503 when degraded** (`D7`) so the deploy gate fails |

## Environment

| Variable | Where it is set | Value | Absence |
|---|---|---|---|
| `SUPABASE_SERVICE_ROLE_KEY` | Render, **declared `sync: false` in `render.yaml` — its value lives only in the dashboard, so a deploy step must confirm it** | the service-role key | the route refuses `503`; `database.py`'s fallback to the publishable key must be disabled for this route (`D7`) — today it would make every insert fail under RLS instead |
| `PUBLIC_RATE_LIMIT_SALT` | `render.yaml` (`sync: false`) + the dashboard, **new** | ≥ 32 bytes of entropy, generated once | `503`; `/health` `degraded` |
| `TRUST_PROXY_HEADERS` | `render.yaml`, value `1`, **new** | exactly `1` in production; `0` is legal locally and means "do not trust headers" | `503`; `/health` `degraded` |
| `PUBLIC_RATE_LIMIT_PER_HOUR` | optional | 5 | defaults to 5 |
| `PUBLIC_PROBE_LIMIT_PER_HOUR` | optional | 60 | defaults to 60 |
| `ALLOWED_ORIGINS` | Render (already set) | must include the public page's origin | the browser blocks the call; no server-side symptom |

Both new variables also belong in `backend/.env.example`, so a developer is not
left guessing what the route needs (review-01 R-12).

`ALLOWED_ORIGINS` is the one existing variable whose value this Unit makes
load-bearing for a new reason: the public page lives on a different path but the
same origin, so no new entry is needed **unless** U5 serves the form from a
different host. Stated because the team's rule is that a new frontend domain is a
backend environment change.

## The migration (005)

One file, forward-only, idempotent, applied by hand in the Supabase SQL editor —
the same procedure as 001–004, because that is how this project has applied every
schema change and inventing a second path now would be worse than the manual one.

```sql
CREATE TABLE IF NOT EXISTS public.public_submission_events (
    id TEXT PRIMARY KEY,
    -- SET NULL, not CASCADE: deleting a workspace must not hand its callers their
    -- slots back (review-01 R-10); the caller-first count survives the deletion
    workspace_id TEXT REFERENCES public.workspaces(id) ON DELETE SET NULL,
    caller_hash TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('request', 'admitted')),
    message_key TEXT,
    accepted_at TIMESTAMPTZ NOT NULL
);

-- the admission count and the repeat check
CREATE INDEX IF NOT EXISTS idx_public_events_window
    ON public.public_submission_events (workspace_id, caller_hash, accepted_at DESC);
-- the probe budget, which counts a caller across every workspace (review-01 R-15)
CREATE INDEX IF NOT EXISTS idx_public_events_caller
    ON public.public_submission_events (caller_hash, accepted_at DESC);
-- the global sweep, which has no predicate but the clock
CREATE INDEX IF NOT EXISTS idx_public_events_expiry
    ON public.public_submission_events (accepted_at);

ALTER TABLE public.public_submission_events ENABLE ROW LEVEL SECURITY;
-- no policy on purpose: every role but service_role is denied

-- BOTH functions live in this file, not in a comment (review-01 R-01):
--   public_request_gate(caller_hash, workspace_id?, now, probe_limit)
--       -> one 'request' row, or over_budget(seconds); runs the sweep
--   public_submission_attempt(...)
--       -> 'stored' | 'repeat' | 'rate_limited(seconds)'
-- The admitted row is inserted WITH outcome = 'admitted'; the earlier sketch
-- omitted it and would have raised a not-null violation on the first submission.

REVOKE EXECUTE ON FUNCTION public.public_request_gate(...)        FROM PUBLIC, anon, authenticated;
REVOKE EXECUTE ON FUNCTION public.public_submission_attempt(...)  FROM PUBLIC, anon, authenticated;
GRANT  EXECUTE ON FUNCTION public.public_request_gate(...)        TO service_role;
GRANT  EXECUTE ON FUNCTION public.public_submission_attempt(...)  TO service_role;
```

`outcome` carries the distinction NFR-S8 needs after the metered gate: a `request`
row is a metered request, an `admitted` row is one of the five.

**Order of the two calls.** The slug is resolved **before** the gate, so a
`request` row can carry the workspace it named (`null` for an unknown, closed or
weak slug). `logical-components.md` shows that order; an earlier revision put the
gate first, which would have made the column always null (review-01 R-08).

## Capacity and cost

| Resource | Change |
|---|---|
| Render instance | None — one route on an existing worker; the 32 KB ceiling is what keeps it that way |
| Supabase | One table whose steady-state size is one hour of requests; two indexes on it |
| Model spend | **The only new cost**: one paid call per stored public record, in the next run |
| Free-tier limits | The Supabase free tier's database size and the Render instance are unchanged in kind |

The cost line is the only one an owner can influence, and the door being closed by
default is the control.

## What this Unit does not need, and why it is worth saying

| Thing | Not needed because |
|---|---|
| A queue or worker for submissions | The write is synchronous and small; the analysis is the existing run |
| A cache (Redis) | The rate limit lives in Postgres, and one worker has nothing to share |
| A CDN or WAF rule | The body ceiling and the per-network limit are in the app; a WAF would be a second cost and a second thing to configure |
| A scheduled job | Expiry rides the request (scalability-design.md) |
| A new Supabase project for tests | Wanted, not needed: NFR-P6's concurrency test is skipped and reported unproven until `SUPABASE_TEST_URL` exists (see `cicd-pipeline.md`) |
| A background thread for the submission | It is one transaction; the existing run worker is unrelated |

## Dependencies on other Units' infrastructure

| Dependency | Owner | Effect if missing |
|---|---|---|
| Migration 005 applied | this Unit | the route answers `503`; `/health` `degraded` |
| `expose_headers` on CORS (`D6`) | U1's `main.py` | the browser cannot read `Retry-After`; the wait still arrives in the body |
| 64-bit slugs (`D2`) | U1's workspace creation | every workspace stays closed to the public door |
| `allow_public_submissions=false` default (`D3`) | migration 004, applied | the door would be open on every existing workspace |

## Sources

- Hosting and the one-worker/512 MB topology from `aidlc/spaces/default/memory/team.md` > Deployment.
- The migration-by-hand procedure from `backend/database/migrations/001`–`004`.
- The grant pattern from `migrations/004_public_door_and_grants.sql`, verified live.
