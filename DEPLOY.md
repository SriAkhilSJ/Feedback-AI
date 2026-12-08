# Deployment

The platform runs on three hosts because the FastAPI backend cannot run on
Vercel: its dependencies install to well over the 250 MB unzipped limit for
Vercel Python functions.

| Component | Host | URL |
|---|---|---|
| Frontend (Vite/React) | Vercel | https://feedback-ai-omega.vercel.app |
| Backend (FastAPI) | Render | https://feedback-ai-api-c2na.onrender.com |
| Database / Auth | Supabase | `https://xqvyonmuzodxxktsrplx.supabase.co` |

Health: <https://feedback-ai-api-c2na.onrender.com/health>

## Backend on Render

`render.yaml` is a Render Blueprint: one Python web service rooted at
`backend/`.

| Variable | Value |
|---|---|
| `PYTHON_VERSION` | `3.11.9` |
| `ENVIRONMENT` | `production` |
| `ALLOWED_ORIGINS` | the Vercel origin(s), comma-separated |
| `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_SERVICE_ROLE_KEY` | project values |
| `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL`, `LLM_API_KEY` | the analysis provider |
| `PUBLIC_RATE_LIMIT_SALT` | **required**, at least 32 random bytes |
| `TRUST_PROXY_HEADERS` | **required**, `1` on Render |
| `PUBLIC_RATE_LIMIT_PER_HOUR` | optional; default 5 |

`/health` answers **503** while either required door setting is missing, and
Render's health check then fails the deploy. That is deliberate: a service whose
public form cannot serve should not go live.

Free instances sleep after 15 minutes; the first request afterwards takes
~30 seconds to wake.

## Frontend on Vercel

Project `feedback-ai`, root `frontend`. Environment variables for **Production**
and **Preview**:

```
VITE_API_BASE_URL     = https://feedback-ai-api-c2na.onrender.com/api
VITE_SUPABASE_URL     = https://xqvyonmuzodxxktsrplx.supabase.co
VITE_SUPABASE_ANON_KEY= sb_publishable_…
```

The API base URL is compiled into the bundle, so changing it requires a
redeploy.

## Database

Migrations live in `backend/database/migrations/` and are applied in order
(001–006). They create the workspace/membership tables, runs and files,
analysis results, themes, trend points, the public door functions and grants,
and the export indexes.

## Local development

```bash
cd backend
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend
npm install
npm run dev
```

Without Supabase keys the API cannot resolve a session, so the frontend shows
its sign-in screen; the API itself still starts and `/health` reports
`database_connected: false`.
