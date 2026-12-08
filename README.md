# AI Feedback Intelligence System

Multi-tenant feedback analytics: ingest feedback, analyse it with a language
model, and give the team a dashboard, themes, trends, exports and reports.

Built for the Lunetron Web Services internship project.

---

## What it does

- **Ingest** — CSV, XLSX and ZIP uploads, plus an anonymous public feedback
  door. Columns are mapped automatically; duplicates are skipped; PII is masked
  before storage.
- **Analyse** — each record is scored for sentiment and category and given a key
  phrase by the configured model provider. The provider's name is recorded with
  every result, so a change of provider is visible in the data.
- **Report** — a dashboard (CSAT, NPS, sentiment, counts), recurring themes with
  intensity, trend points, an exportable records CSV, and PDF/CSV reports that
  are composed from the same facts the dashboard reads.
- **Isolate** — workspaces are the tenancy boundary. A session names one
  workspace, and every read and write is scoped to it. Members hold `owner`,
  `admin` or `member` roles.

---

## Stack

| Layer | Technology |
|---|---|
| Frontend | React 19, Vite, Tailwind CSS, Recharts |
| Backend | FastAPI, Pydantic v2, Uvicorn |
| Analysis | Any OpenAI-compatible provider: `gemini`, `openai`, or a named endpoint |
| Database / Auth | Supabase Postgres with Row Level Security, Supabase Auth |
| Reports | ReportLab (PDF), stdlib `csv` (CSV) |
| Tests | pytest + coverage (gate: 80%), Vitest, Playwright |

There is **no** vector store, embeddings or RAG path in this code base. The
assistant-style answers come from the analysis pipeline and the dashboard's
computed facts, not from a retrieval index.

---

## Architecture

```
backend/
  app/
    main.py                  application, routers, health check
    config.py                settings (env-driven, no magic numbers in services)
    database.py              Supabase client, token resolution, health probe
    core/
      session.py             bearer token -> session (one workspace, one role)
      scope.py               the only workspace-scoped read/write helpers
      errors.py              one error shape for every route
      masking.py             PII masks applied before storage
      csv_safety.py          formula neutralisation for exports
      failures.py            provider failure taxonomy
      db_retry.py            bounded retries for transient database errors
      redaction.py, logfields.py, failures.py
    middleware/
      body_ceiling.py        request-body ceiling for the public door
    routes/
      auth.py                GET  /api/auth/me
      workspaces.py          GET/POST /api/workspaces, DELETE /api/workspaces/{id}
      feedback.py            runs: start, poll, stream; paged records
      dashboard.py           GET  /api/dashboard
      public.py              POST /api/public/{slug}/feedback
      records.py             GET  /api/records/export
      members.py             workspace membership management
      reports.py             GET  /api/reports/{format}
    services/
      analysis.py            provider chosen by configuration
      intake.py              CSV/XLSX/ZIP parsing, mapping, dedupe
      runs.py                run lifecycle, batching, progress, stall handling
      masking.py, themes.py, metrics.py, dashboard.py
      public_form.py         the anonymous door (validation, metering, admission)
      records_export.py      streamed CSV export
      reports/               compose -> facts -> render_csv / render_pdf
  database/migrations/       001..006, applied in order
  tests/                     19 files, ~95% coverage
frontend/                    React app
render.yaml                  Render blueprint for the API
DEPLOY.md                    host setup and live URLs
```

---

## API

All routes are under `/api`. Data routes need `Authorization: Bearer <supabase
access token>`; the workspace is chosen with `X-Workspace-Id` when the caller
belongs to more than one.

| Method | Path | Role | Purpose |
|---|---|---|---|
| GET | `/auth/me` | any session | caller, active workspace, memberships |
| GET | `/workspaces` | any session | workspaces the caller belongs to |
| POST | `/workspaces` | authenticated | create a workspace, caller becomes owner |
| DELETE | `/workspaces/{id}?confirm=<slug>` | owner | delete the workspace and its data |
| POST | `/feedback/run` | owner, admin | start an analysis run from uploaded files |
| GET | `/feedback/runs/{id}` | member | run state, per-file results, counts |
| GET | `/feedback/runs/{id}/stream` | member | the same state as server-sent events |
| GET | `/feedback?page&size` | member | paged records with their analysis |
| GET | `/dashboard` | member | metrics, themes, trends, recommendations |
| POST | `/public/{slug}/feedback` | anonymous | the public feedback door |
| GET | `/records/export` | owner, admin | streamed CSV of every record |
| GET | `/workspaces/{id}/members` | member | membership list |
| PATCH | `/workspaces/{id}/members/{member_id}` | owner, admin | change a role |
| DELETE | `/workspaces/{id}/members/{member_id}` | owner, admin | remove a member |
| DELETE | `/workspaces/{id}/members/me` | member | leave a workspace |
| GET | `/reports/{format}` | member | `pdf` or `csv` report |
| GET | `/health` | none | readiness; `503` when degraded |

---

## Configuration

Copy `backend/.env.example` to `backend/.env` and set:

| Variable | Why |
|---|---|
| `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_SERVICE_ROLE_KEY` | database and auth |
| `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL`, `LLM_API_KEY` | the analysis provider |
| `PUBLIC_RATE_LIMIT_SALT` | required: at least 32 bytes; hashes the caller address |
| `TRUST_PROXY_HEADERS` | required: `1` behind a platform proxy, `0` otherwise |
| `PUBLIC_RATE_LIMIT_PER_HOUR` | admission cap per caller per workspace (default 5) |
| `PUBLIC_PROBE_LIMIT_PER_HOUR` | every-request cap, including refused lookups |
| `ALLOWED_ORIGINS` | comma-separated browser origins for CORS |

`/health` answers **503** while `PUBLIC_RATE_LIMIT_SALT` or
`TRUST_PROXY_HEADERS` is missing, so a deploy whose door cannot serve fails its
health gate instead of going live.

### The public door

A workspace's door opens only when both are true:

1. its slug ends in **16 hex characters** (`crusor-ai-1a16302dbb572d84`), and
2. `workspaces.settings.allow_public_submissions` is `true`.

Addresses are keyed on the **right-most public** `X-Forwarded-For` hop: forged
left-hand entries and the platform's own private hop are skipped, so the meter
follows the visitor rather than the proxy. A repeat of the same message from the
same caller within an hour is accepted without being stored again.

---

## Run it locally

```bash
# backend
cd backend
py -3.11 -m venv venv          # recreate if the shipped venv came from another machine
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

```bash
# frontend
cd frontend
npm install
npm run dev
```

API docs: <http://localhost:8000/docs>

---

## Tests

```bash
python -m pytest backend/tests -q --cov=backend/app --cov-report=term-missing --cov-fail-under=80
```

`check.ps1` runs the full gate: frontend lint, build, tests, bundle budget,
backend compile, backend tests with coverage, and a live health probe.

Current state: **288 passed, 8 skipped, 95% coverage**.

---

## Deployment

See [DEPLOY.md](DEPLOY.md). The API runs on Render, the frontend on Vercel, and
the database and auth on Supabase.
