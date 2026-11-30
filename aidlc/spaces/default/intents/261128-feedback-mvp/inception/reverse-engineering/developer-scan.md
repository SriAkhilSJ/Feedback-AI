## Developer Code Scan Results

### Scan Coverage
- **Analyzed deeply**:
  - `backend/app/main.py`, `backend/app/config.py`, `backend/app/database.py`
  - `backend/app/routes/` — all 11 modules (`auth`, `workspaces`, `upload`, `feedback`, `analysis`, `trends`, `issues`, `recommendations`, `chatbot`, `integrations`, `reports`)
  - `backend/app/schemas/` — all 8 modules (`auth`, `chatbot`, `datasets`, `feedback`, `integrations`, `issues`, `recommendations`, `reports`)
  - `backend/app/services/` — all 13 modules (`data_store`, `preprocessing`, `sentiment`, `categorization`, `topic_extraction`, `file_processor`, `issue_detection`, `priority_engine`, `recommendation_engine`, `historical_analysis`, `chatbot_service`, `report_generator`)
  - `backend/database/supabase_schema.sql`, `backend/database/grant_permissions.sql`
  - `backend/requirements.txt`, `backend/.env.example`
  - `backend/sample_data/generate_samples.py`, `backend/sample_data/September_Feedback.csv`, `backend/sample_data/November_Feedback.csv`
  - `frontend/src/App.jsx`, `frontend/src/main.jsx`
  - `frontend/src/services/api.js`, `frontend/src/services/supabaseClient.js`
  - `frontend/src/context/AuthContext.jsx`, `frontend/src/context/WorkspaceContext.jsx`
  - `frontend/src/layouts/DashboardLayout.jsx`, `frontend/src/components/Sidebar.jsx`, `frontend/src/components/Navbar.jsx`, `frontend/src/components/Canvas3D.jsx`
  - `frontend/src/pages/` — all 15 pages (`Landing`, `Login`, `Register`, `Dashboard`, `FeedbackCollection`, `UploadDatasets`, `Integrations`, `FeedbackAnalysis`, `IssueDetection`, `TrendAnalysis`, `Recommendations`, `Chatbot`, `Reports`, `DatasetHistory`, `Settings`)
  - `frontend/package.json`, `frontend/vite.config.js`, `frontend/tailwind.config.js`, `frontend/postcss.config.js`, `frontend/.oxlintrc.json`, `frontend/index.html`, `frontend/vercel.json`, `frontend/.env.example`, `frontend/README.md`
  - `README.md`, `DEPLOY.md`, `render.yaml`, `.gitignore`, `start_all.ps1`, `start_backend.ps1`, `start_backend.bat`, `start_frontend.ps1`, `start_frontend.bat`
  - `Blueprint.html` — document structure, navigation scaffold, and section headings
- **Skimmed only**:
  - `frontend/src/App.css`, `frontend/src/index.css` — Tailwind layers and glassmorphism utilities, styling only
  - `frontend/src/assets/hero.png`, `react.svg`, `vite.svg`, `frontend/public/favicon.svg`, `icons.svg` — static assets
  - `Blueprint.html` — body content below the scaffold (static design mock, no runtime logic)
  - `frontend/src/pages/Settings.jsx` — render body below the members tab
  - `backend/sample_data/October_Feedback.xlsx` — binary workbook; its column shape was inferred from `generate_samples.py` lines 112–122
- **Left out**:
  - `backend/venv/` — Python virtualenv, gitignored
  - `frontend/node_modules/` — installed dependencies, gitignored
  - `frontend/dist/`, `frontend/.vite/` — build output
  - `__pycache__/` and `*.pyc` throughout
  - `frontend/.vercel/` — deployment tool cache, gitignored
  - `.aidlc/`, `aidlc/`, `.opencode/`, `.agents/` — AI-DLC's own install; `AGENTS.md` and `.gitignore` were read only outside their AI-DLC marked sections
  - `.github/` — does not exist in this repository

### Packages Found
- `backend` — Python application package (`app`) — Python 3.10+ — FastAPI REST service, NLP pipeline, persistence adapter
- `frontend` — npm workspace (`"name": "frontend"`, private) — JavaScript / JSX — Vite + React single-page application
- (no monorepo tooling, no shared library; the two packages communicate only over HTTP)

### Build System
- **Type**: pip + `requirements.txt` (backend, no lockfile, floor-only versions); npm + `package-lock.json` (frontend)
- **Config Files**: `backend/requirements.txt`, `frontend/package.json`, `frontend/package-lock.json`, `frontend/vite.config.js`, `frontend/postcss.config.js`, `frontend/tailwind.config.js`, `frontend/.oxlintrc.json`, `render.yaml`, `frontend/vercel.json`
- **Build Dependencies**: `frontend` has no build dependency on `backend`; both are deployed independently (Vercel for the SPA, Render for the API). The SPA binds to the API through `VITE_API_BASE_URL` at build time.

### APIs Discovered
- REST (FastAPI) — `backend/app/routes/` — 31 HTTP handlers across 11 routers, all mounted under `/api` except two health paths
  - Health 2 (`GET /health`, `GET /api/health`), Root 1 (`GET /`), Auth 3, Workspaces 2, Upload 4, Feedback 2, Analysis 3, Trends 2, Issues 2, Recommendations 2, Chatbot 2, Integrations 4, Reports 2
- PostgreSQL RPC surface — `backend/database/supabase_schema.sql` — 1 `SECURITY DEFINER` function (`match_feedback_records`, pgvector cosine k-NN) plus 1 helper (`is_workspace_member`) and 1 trigger (`on_auth_user_created`)
- Third-party HTTP surface consumed inbound — `POST /api/integrations/webhook/{api_key}` (unauthenticated in practice, see debt signals)
- Third-party HTTP surface consumed outbound — `httpx` GET in `backend/app/routes/integrations.py:122` (arbitrary operator-supplied URL scrape)
- No GraphQL, gRPC, WebSocket, or message-queue surface exists

### Frameworks & Libraries
- `fastapi` — `>=0.110.0` — HTTP framework and OpenAPI generation
- `uvicorn[standard]` — `>=0.28.0` — ASGI server
- `pydantic` / `pydantic-settings` — `>=2.6.0` / `>=2.2.0` — request/response schemas, environment settings
- `supabase` — `>=2.3.0` — PostgREST/Auth client used as the only database driver
- `pandas` — `>=2.2.0` — CSV/Excel parsing and column profiling
- `openpyxl` — `>=3.1.2` — `.xlsx` reader engine
- `scikit-learn` — `>=1.4.0` — imported for `TfidfVectorizer` in `topic_extraction.py`, never invoked
- `nltk` — `>=3.8.1` — VADER sentiment lexicon
- `reportlab` — `>=4.1.0` — PDF report composition
- `beautifulsoup4` + `httpx` — `>=4.12.0` / `>=0.27.0` — URL scrape
- `react` / `react-dom` — `^19.3.1` — UI runtime
- `react-router-dom` — `^7.18.6` — client routing
- `vite` — `^8.3.6` — dev server and bundler
- `tailwindcss` — `^3.4.19` (+ `postcss`, `autoprefixer`) — utility CSS
- `recharts` — `^3.11.0` — dashboard charts
- `framer-motion` — `^14.14.0` — landing-page motion
- `three` / `@react-three/fiber` / `@react-three/drei` — `^0.187.0` / `^9.8.2` / `^10.7.9` — 3D hero visual
- `lucide-react` — `^1.77.0` — icon set
- `axios` — `^1.21.1` — HTTP client wrapper
- `@supabase/supabase-js` / `@supabase/ssr` — `^2.119.2` / `^0.12.7` — browser auth client
- `oxlint` — `^1.90.0` — JavaScript linter

### Test Coverage
- **Test Directories**: none
- **Test Frameworks**: none declared. No `pytest`, `unittest`, `vitest`, `jest`, or Playwright dependency in either manifest; no `conftest.py`, `pytest.ini`, `tox.ini`, or `vitest.config.*` anywhere outside `backend/venv/`
- **Coverage Config**: absent. No coverage tool, threshold, or CI gate exists

### Code Quality Indicators
- **Linting**: frontend only — `oxlint` with `frontend/.oxlintrc.json` (`react/rules-of-hooks: error`, `react/only-export-components: warn`), runnable via `npm run lint`. The backend has no linter, formatter, or type-checker configured (no `ruff`, `flake8`, `black`, `mypy`, `pyproject.toml`).
- **CI/CD**: no pipeline files. `.github/` does not exist; no `.gitlab-ci.yml`, `Jenkinsfile`, or equivalent. Deployment is declarative only — `render.yaml` (Render Blueprint, `rootDir: backend`, `healthCheckPath: /health`) and `frontend/vercel.json` (SPA rewrite to `/index.html`). Nothing gates a merge.
- **Documentation**: strong for a project of this size. Root `README.md` (139 lines) documents purpose, stack, directory tree, local setup, Supabase bootstrap, identifier conventions, and an evaluation walkthrough. `DEPLOY.md` documents the two-host split, the 250 MB Vercel limit that forced it, the Render Blueprint steps, and the env-var matrix. `backend/database/supabase_schema.sql` is heavily commented section by section and explains its own RLS rationale. Service modules carry purpose docstrings on the public method of each class. Weak spots: `frontend/README.md` is the untouched Vite template, `frontend/index.html` still has `<title>frontend</title>`, and there is no architecture decision record anywhere.

### Technical Debt Signals
- **Undefined symbol on a live route** — `backend/app/routes/workspaces.py:47` references `WorkspaceRole.OWNER`, but only `UserRole` is imported (line 3). `POST /api/workspaces` raises `NameError` → 500 on every call. The SPA never calls this endpoint (workspace creation is client-side in `WorkspaceContext.jsx:60`), so the defect is masked.
- **Dead code after return** — `backend/app/routes/analysis.py:131-142`, an 11-line block re-computing sentiment counts is unreachable behind the `return` at line 129.
- **Client method with no server route** — `frontend/src/services/api.js:39` posts to `/upload/column-mapping`; `backend/app/routes/upload.py` defines no such handler and `ColumnMappingRequest` (`schemas/datasets.py:34`) is consumed nowhere.
- **Two pages are UI-only while their backend exists** — `frontend/src/pages/Integrations.jsx` imports no API module: the "Inspect & Ingest" button (line 85) has no handler, and the ingestion API key is synthesised client-side at line 11. `POST /api/integrations/crawl` and `POST /api/integrations/webhook/{api_key}` are therefore unreachable from the product UI.
- **Hard-coded backend URL outside the client** — `frontend/src/pages/Reports.jsx:13` builds `http://localhost:8000/api/reports/download/...` by string concatenation instead of using `VITE_API_BASE_URL`, so PDF/CSV export fails against the deployed Render host. It also bypasses `reportsApi` entirely.
- **Authentication is not enforced** — `backend/app/routes/auth.py:62-70` returns a hard-coded profile for any caller; no route declares an auth dependency and no code verifies the `Authorization: Bearer` header that `frontend/src/services/api.js:13-19` attaches. `SUPABASE_JWT_SECRET` is read into settings (`config.py:32`) and never used. Tenant isolation rests solely on the caller-supplied `workspace_id` query parameter.
- **Unauthenticated webhook** — `backend/app/routes/integrations.py:182-183` accepts `api_key` as a path parameter and never checks it; line 195 hard-codes `workspace_id: "ws-enterprise-01"`. Combined with a source-committed key literal at line 42 (`lws_live_enterprise_9981`), the ingestion door is open to anyone who can reach the host.
- **Two unsynchronised stores** — module-level lists in `backend/app/services/data_store.py:6-9` (seeded at import by `init_default_samples_if_empty()`, line 48) sit beside Supabase. `POST /api/upload/files` writes both, but `GET /api/recommendations`, `PATCH /api/issues/{id}`, `GET /api/trends/compare`, and `GET /api/reports/download/{id}` read the in-memory list only. After a Render restart those endpoints return the auto-seeded demonstration cohorts while the dashboard returns Supabase rows — the UI shows two different truths.
- **Cross-tenant fallbacks** — `analysis.py:35-45`, `issues.py:44-46`, and `chatbot_service.py:19-20` all fall back to "return every record in the store" when the workspace filter yields nothing. Any workspace id with no data inherits another tenant's records.
- **Silent persistence failure** — `backend/app/routes/feedback.py:76-77` swallows every Supabase insert exception with `except Exception: pass`; the caller receives `200` and a record that exists only in process memory. `upload.py:134` logs at `warning` and continues, so a failed cloud write is invisible to the UI.
- **Capability claims exceeding the code** — `topic_extraction.py:3` imports `TfidfVectorizer` and never calls it; lines 38-45 substitute the first three unique words of length ≥ 3. `chatbot_service.py` is deterministic keyword-intent routing, not retrieval-augmented generation: nothing in the repository generates an embedding, so the `embedding vector(384)` column, the HNSW index, and `match_feedback_records()` (`supabase_schema.sql:157-322`) have no writer. `routes/chatbot.py:44` hard-codes `similarity=0.92` for every citation.
- **README and landing copy overstate the pipeline** — README line 16-17 and `Landing.jsx:167` describe TF-IDF extraction, 384-dimensional semantic search, and a RAG assistant, none of which run.
- **Unused imports and dead parameters across the backend** — `Query` in `feedback.py:1`, `Counter` in `analysis.py:3`, `BackgroundTasks`/`HTTPException` in `upload.py:3`, `os` in `database.py:1`; the `api_key` path parameter in the webhook handler; `time_range` accepted by `GET /api/analysis/overview` and ignored.
- **`print()` where a logger exists** — `backend/app/services/data_store.py:45`.
- **Duplicated ingestion logic** — `routes/upload.py:184-221` (`load_sample_datasets`) re-implements `services/data_store.py:11-45` (`init_default_samples_if_empty`) with a different path-resolution order.
- **Fragile cohort matching** — `routes/trends.py:76-87` and `chatbot_service.py:31-32` select cohorts by substring-matching `"sep"`/`"09"`/`"nov"`/`"11"` against dataset ids and dates, then silently substitute a hard-coded default cohort when the match fails.
- **`PriorityEngine` and `IssueDetector` disagree** — `services/issue_detection.py:53-60` computes an `avg_score`, conditionally raises it by 1.5, and stores that as `severity`, but derives `priority` from a fresh `PriorityEngine.calculate_priority()` call using a fixed `-0.7` sentiment and only the first record's text. `severity` and `priority` can point in opposite directions.
- **Empty-cohort arithmetic masks zero** — `historical_analysis.py:16-17` uses `len(records_a) or 1`, so an empty cohort reports 1 record and 0.0% rather than "no data".
- **Vite template residue** — `frontend/src/App.css` (2.9 KB template rules alongside Tailwind), `src/assets/react.svg`, `src/assets/vite.svg`, `index.html` title, `package.json` `version: "0.0.0"`.
- **Unpinned Python dependencies** — `requirements.txt` uses `>=` floors only with no lockfile; a Render rebuild can resolve different versions than a local one. `scikit-learn` is a ~120 MB tail dependency present only to support an unused import.
- **No test, no CI, no merge gate** — nothing in the repository verifies any of the above automatically.

## Handoff Summary
- **Intent-relevant finding**: The application is a functional single-tenant-in-practice demo of a multi-tenant SaaS: the seven-stage feedback pipeline (`routes/upload.py:32` → `FileProcessor.process_dataset` → `preprocess`/`sentiment`/`categorize`/`topics`/`priority`/`cluster`/`recommend`) genuinely runs end-to-end and produces the dashboard numbers, but the two product pillars the README sells — semantic retrieval (`supabase_schema.sql:158` `embedding vector(384)`, line 287 `match_feedback_records`) and the RAG assistant (`services/chatbot_service.py`) — are not implemented: no code path ever writes an embedding, and the "assistant" is a five-branch `if` over substring matches. Any work on the intent that assumes retrieval, grounding, or citation similarity is built on code that does not exist yet.
- **Risks / follow-up**: (1) **Tenant isolation is a client promise, not an enforced boundary** — no route authenticates; `workspace_id` arrives as a query parameter; and four read paths fall back to returning every stored record when the filter is empty (`analysis.py:35-45`, `issues.py:44-46`, `chatbot_service.py:19-20`). Any multi-tenant feature inherits this. (2) **The in-memory store and Supabase diverge after a restart** — `data_store.py:48` seeds demo cohorts at import, and four endpoints read only that list, so a fresh Render instance serves demonstration data on Recommendations, Issue PATCH, Trends compare, and Report download while the Dashboard serves cloud data. (3) **`POST /api/workspaces` is dead on arrival** — `workspaces.py:47` raises `NameError` on every call; the SPA hides it by creating workspaces client-side only. (4) **`POST /api/integrations/webhook/{api_key}` accepts unauthenticated writes into a hard-coded workspace** (`integrations.py:195`); treat the ingestion door as open until it is closed. (5) **Report export is broken in production** — `Reports.jsx:13` targets `localhost:8000`. (6) **No tests and no CI exist**, so every change to the pipeline is unverified; a Build and Test stage would start from zero baseline instrumentation, not a green suite. (7) `backend/.env` is present on disk (gitignored) and evidently holds live Supabase credentials; `SUPABASE_SERVICE_ROLE_KEY` bypasses RLS by design (README lines 115-119), so the backend's own SQL paths are not constrained by the policies in `supabase_schema.sql`.
