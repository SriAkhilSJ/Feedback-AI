# Deployment

The platform is split across two hosts because the FastAPI backend cannot run on
Vercel: its dependencies (pandas, scikit-learn, nltk, reportlab) install to
~317 MB, above the 250 MB unzipped limit for Vercel Python functions.

| Component | Host | URL |
|---|---|---|
| Frontend (Vite/React) | Vercel | https://feedback-ai-omega.vercel.app |
| Backend (FastAPI) | Render (free web service) | https://feedback-ai-api-h13q.onrender.com |
| Database / Auth | Supabase | `https://xqvyonmuzodxxktsrplx.supabase.co` |

Live health check: https://feedback-ai-api-h13q.onrender.com/health

## 1. Backend on Render

`render.yaml` at the repository root is a Render Blueprint. It defines one
free Python web service rooted at `backend/`.

1. Open <https://dashboard.render.com/blueprints> → **New Blueprint Instance**.
2. Connect the GitHub repository `SriAkhilSJ/Feedback-AI` and select the `main` branch.
3. Render reads `render.yaml` and asks for the values marked `sync: false`:

   | Variable | Value |
   |---|---|
   | `ALLOWED_ORIGINS` | `https://feedback-ai-omega.vercel.app` (comma-separate extra origins) |
   | `SUPABASE_URL` | your project URL |
   | `SUPABASE_KEY` | publishable key (`sb_publishable_…`) |
   | `SUPABASE_SERVICE_ROLE_KEY` | secret/service key — server side only |
   | `GEMINI_API_KEY` | optional, reserved for the LLM path |

   Copy the three Supabase values from `backend/.env` locally.
4. Deploy. The service name `feedback-ai-api` yields
   `https://feedback-ai-api.onrender.com` unless the name is taken.
5. Confirm `https://<service>.onrender.com/health` returns
   `{"status":"healthy","database_connected":true}`.

Free instances sleep after 15 minutes of inactivity; the first request after
that takes ~30 s to wake.

## 2. Point the frontend at it

In Vercel → project `feedback-ai` → Settings → Environment Variables, set for
**Production** and **Preview**:

```
VITE_API_BASE_URL = https://<service>.onrender.com/api
```

Then redeploy (`vercel --prod`, or push to `main`).

## 3. Custom domain (optional)

Vercel → Settings → Domains. If you add one, append it to the backend's
`ALLOWED_ORIGINS` or the browser will block API calls with a CORS error.

## Local development

```bash
# backend
cd backend
py -3.11 -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# frontend
cd frontend
npm install
npm run dev
```

Without Supabase keys the backend runs its in-memory engine and the frontend
auto-logs in with demo credentials — the full UI remains explorable.
