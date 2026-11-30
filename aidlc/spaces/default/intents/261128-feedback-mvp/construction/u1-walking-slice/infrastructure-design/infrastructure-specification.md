# Infrastructure Specification — u1-walking-slice

**Stage:** Infrastructure Design · **Unit:** U1 · **Date:** 2026-11-29
**Sources:** `nfr-design/*`, `inception/practices-discovery/team-practices.md` (`## Deployment`), `inception/domain-design/components.md` (the components this infrastructure hosts), `functional-design/functional-spec.md` (the workflows it must carry), `render.yaml`, `frontend/vercel.json`

## Topology — unchanged from what the repository declares

| Tier | Host | Configuration |
|---|---|---|
| API | Render free web service | `render.yaml`: `rootDir: backend`, `uvicorn app.main:app`, `PYTHON_VERSION 3.11.9`, health check `/health`, plan free |
| SPA | Vercel | Vite build from `frontend/`, SPA rewrite in `frontend/vercel.json` |
| Database | Supabase Postgres | schema applied by hand; one project |
| Auth | Supabase Auth | tokens issued here; the API validates them |

## Why no new infrastructure

The NFR design decided against a cache, a queue and a metrics stack. Each would be a second system to operate for a load the free tier already handles, and the deadline does not fund it. The walking slice runs on the topology that exists.

## Configuration contract

| Setting | Where | Notes |
|---|---|---|
| `PORT` | Render | injected by the host |
| `ENVIRONMENT` | Render | `production` |
| `ALLOWED_ORIGINS` | Render | must list every Vercel origin; a new frontend domain is a backend change |
| `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_SERVICE_ROLE_KEY` | Render, `sync: false` | secrets set in the dashboard |
| `LLM_PROVIDER`, `GEMINI_API_KEY`, `OPENAI_API_KEY` | Render, `sync: false` | one provider key is enough; a missing key refuses runs only |
| `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_BASE_URL` | Vercel | `VITE_API_BASE_URL` must equal `<api-host>/api` |

## Runtime limits the design accounts for

- The free instance sleeps after 15 minutes and takes ~30 s to wake; the UI states this rather than looking hung.
- One Uvicorn worker: nothing depends on process-local state; the run's state and heartbeat are rows.
- No background worker process: the run executes as a task inside the API process.

## Database changes

The schema is applied by hand in the Supabase SQL editor, forward-only and idempotent. A column or table is added before the code that uses it and is never dropped in the release that stops writing to it — the revert-only rollback path depends on that.
