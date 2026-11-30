# Build Instructions

**The one command:** `powershell -NoProfile -ExecutionPolicy Bypass -File check.ps1` from the
repository root. It is the intent's recorded construction verification command and runs every
gate in the order a merge meets them.

## Prerequisites

| Tool | Version | Why |
|---|---|---|
| Python | 3.11.9 | the backend's runtime, and Render's `PYTHON_VERSION` |
| Node | 20+ | the SPA's build and test runner |
| Supabase project | one, with migrations 001–006 applied | the store of record; the API refuses without it |
| Environment | `backend/.env` from `backend/.env.example` | Supabase keys, the provider key, `PUBLIC_RATE_LIMIT_SALT`, `TRUST_PROXY_HEADERS` |

## The sequence, and what each step proves

```
npm --prefix frontend run lint                 # oxlint: rules-of-hooks, only-export-components
npm --prefix frontend run build                # vite; source maps off
npm --prefix frontend run test:coverage        # vitest, jsdom, 80% lines on the owned modules
npm --prefix frontend run check:bundle         # the entry chunk's gzip budget
python -m compileall -q backend/app            # every module imports
python -m pytest backend/tests -q --cov=backend/app --cov-report=term-missing --cov-fail-under=80
GET /health                                    # 200 with database_connected true
```

Every step checks its own exit code, so a red gate cannot scroll past.

## Local run

```
# API
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# SPA
cd frontend
npm run dev            # http://localhost:5173, proxying VITE_API_BASE_URL
```

## Deploy

A merge to `main` is the release: Render redeploys the Blueprint, Vercel rebuilds the SPA.
Rollback is `git revert` and a push. The post-deploy check is `/health`, then a real PDF and a
real CSV, then the walkthrough — a deployment is done when the walkthrough passes.

## Known build-time facts

- `reportlab` ships its `Vera` faces inside the wheel: no font in the repository, no download.
- The 3D landing stack (`three`, `@react-three/fiber`, `@react-three/drei`) is its own chunk,
  `lazy()`-loaded; the signed-in entry does not carry it.
- `frontend/.env` holds only `VITE_` publishable values. The service-role and provider keys live
  in the host environments and never in the bundle.
