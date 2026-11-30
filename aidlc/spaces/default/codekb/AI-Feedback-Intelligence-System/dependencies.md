# Dependencies

## Scope

This document records four things: the backend and frontend third-party dependency sets with their risk posture, the internal module dependency graph inside each package, the cross-package contract between the SPA and the API, and the external services the running system reaches.

---

## External Dependencies — Backend (Python)

16 direct requirements in `backend/requirements.txt`, all declared as lower bounds only.

| Package | Declared | Resolved (local venv) | Purpose in this codebase | Import sites | Necessity |
|---|---|---|---|---|---|
| `fastapi` | `>=0.110.0` | 0.162.5 | Routing, validation integration, OpenAPI | `main.py`, all 11 routers | Essential |
| `uvicorn[standard]` | `>=0.28.0` | 0.54.0 | ASGI server | `main.py` (`__main__` only) | Essential |
| `pydantic` | `>=2.6.0` | 2.14.4 | Request/response models, enum coercion | all 8 schema modules | Essential |
| `pydantic-settings` | `>=2.2.0` | 2.15.0 | `Settings` base class | `config.py` | Essential |
| `supabase` | `>=2.3.0` | 2.33.0 (pulls `postgrest` 2.33.0) | PostgREST + Auth client — the sole database driver | `database.py`, 7 routers | Essential |
| `python-dotenv` | `>=1.0.0` | 1.2.4 | `load_dotenv()` at import | `config.py` | Essential |
| `pandas` | `>=2.2.0` | 2.3.3 | CSV/Excel reading, dtype + column-length inference, `iterrows` | `file_processor.py`, `sample_data/generate_samples.py` | Essential |
| `openpyxl` | `>=3.1.2` | 3.1.5 | `.xlsx` engine for `read_excel` | `file_processor.py` | Essential |
| `numpy` | `>=1.26.0` | 2.2.6 | **Never imported by project code** — transitive requirement of pandas/scikit-learn | — | **Declared but unused** |
| `scikit-learn` | `>=1.4.0` | 1.7.2 | `TfidfVectorizer` imported and never instantiated | `topic_extraction.py:3` | **Effectively unused** |
| `nltk` | `>=3.8.1` | 3.10.4 | VADER `SentimentIntensityAnalyzer` + `vader_lexicon` download | `sentiment.py` | Essential (with fallback) |
| `reportlab` | `>=4.1.0` | 5.1.0 | PDF composition | `report_generator.py` | Essential |
| `python-multipart` | `>=0.0.9` | 0.0.32 | `UploadFile`/`Form` parsing | required by `upload.py`, `integrations.py` signatures | Essential |
| `httpx` | `>=0.27.0` | 0.28.1 | Outbound URL scrape | `integrations.py:122` | Essential |
| `beautifulsoup4` | `>=4.12.0` | 4.15.0 | HTML extraction in the scrape | `integrations.py:127` | Essential |
| `email-validator` | `>=2.1.0` | 2.4.0 | Backs `EmailStr` in `UserRegister`, `UserLogin`, etc. | schema-level | Essential |

Transitive packages that matter operationally: `starlette` 1.7.0 (FastAPI's ASGI toolkit), `postgrest` 2.33.0 and `gotrue` (Supabase client splits), `scipy` (scikit-learn's numerical backend), `pillow` (reportlab image support), `regex`/`joblib`/`threadpoolctl`.

### Backend dependency risks

| Risk | Detail |
|---|---|
| **No lockfile** | Every pin is `>=`. There is no `requirements.lock`, `poetry.lock`, `Pipfile.lock`, or `pip-compile` output. Resolution differs between the local venv (built 3.10.9) and Render (3.11.9), and between today and any future rebuild. `starlette 1.7.0` locally is far ahead of what `fastapi>=0.110.0` implies, illustrating how loose the floor is |
| **Deployment size** | `scikit-learn` + `scipy` + `numpy` + `pandas` bring the bundle to ~317 MB, which is the direct cause of the two-host split (`DEPLOY.md:3-5`). Removing the one unused `TfidfVectorizer` import would allow dropping `scikit-learn` and `scipy` |
| **Import-time network call** | `sentiment.py:9` calls `nltk.download('vader_lexicon', quiet=True)` at import. On a network-isolated host this silently degrades to the 9/10-word heuristic, changing every sentiment score, priority score, category-derived issue, and trend number with no error surfaced |
| **Import-time filesystem read** | `data_store.py:48` ingests three data files at import. A missing or renamed `sample_data/` does not crash the app but silently changes what four endpoints return |
| **No vulnerability scanning** | No `pip-audit`, `safety`, or Dependabot configuration. Seven of the packages are security-relevant (`fastapi`, `starlette`, `httpx`, `python-multipart`, `beautifulsoup4`, `pandas`, `nltk`) and none are pinned to a tested patch level |
| **No type-check surface** | `mypy`, `pyright`, `ruff`, `flake8`, `black` are all absent from the manifest and from any config file, so no dependency's type contracts are verified |

---

## External Dependencies — Frontend (npm)

16 runtime + 10 development dependencies in `frontend/package.json`, with a `package-lock.json` (v3) resolving them exactly.

### Runtime

| Package | Declared | Locked | Purpose | Import sites |
|---|---|---|---|---|
| `react` | `^19.3.1` | 19.3.1 | UI runtime | 40 files |
| `react-dom` | `^19.3.1` | 19.3.1 | DOM renderer | `main.jsx` |
| `react-is` | `^19.3.1` | 19.3.1 | Recharts peer requirement | none directly |
| `react-router-dom` | `^7.18.6` | 7.18.6 | Routing | `App.jsx`, `DashboardLayout`, `Navbar`, `Sidebar`, `Landing`, `Login`, `Register`, `Dashboard` |
| `tailwind-merge` | `^3.7.1` | 3.7.1 | **Never imported** — no `cn()` helper exists | — |
| `clsx` | `^2.1.1` | 2.1.1 | **Never imported** | — |
| `axios` | `^1.21.1` | 1.21.1 | HTTP client | `services/api.js` |
| `@supabase/supabase-js` | `^2.119.2` | 2.119.2 | Browser auth + one table insert | `services/supabaseClient.js` |
| `@supabase/ssr` | `^0.12.7` | 0.12.7 | **Never imported** — targets SSR auth flows this SPA does not have | — |
| `recharts` | `^3.11.0` | 3.11.0 | Dashboard and trend charts | `Dashboard.jsx`, `TrendAnalysis.jsx` |
| `framer-motion` | `^14.14.0` | 14.14.0 | Landing-page motion | `Landing.jsx` |
| `lucide-react` | `^1.77.0` | 1.77.0 | All icons | 18 files |
| `three` | `^0.187.0` | 0.187.0 | 3D scene primitives | `Canvas3D.jsx` |
| `@react-three/fiber` | `^9.8.2` | 9.8.2 | React renderer for three | `Canvas3D.jsx` |
| `@react-three/drei` | `^10.7.9` | 10.7.9 | `Float`, `Sphere`, `MeshDistortMaterial`, `OrbitControls` | `Canvas3D.jsx` |

### Development

| Package | Declared | Locked | Purpose |
|---|---|---|---|
| `vite` | `^8.3.6` | 8.3.8 | Dev server and bundler |
| `@vitejs/plugin-react` | `^6.1.2` | 6.3.0 | Oxc-based React transform |
| `tailwindcss` | `^3.4.19` | 3.4.19 | Utility CSS generation |
| `postcss` | `^8.5.33` | 8.5.33 | CSS pipeline |
| `autoprefixer` | `^10.7.0` | 10.7.0 | Vendor prefixes |
| `oxlint` | `^1.90.0` | 1.94.0 | Linter (`npm run lint`) |
| `@types/react` | `^19.3.0` | 19.3.0 | **Unused** — no TypeScript |
| `@types/react-dom` | `^19.3.0` | 19.3.0 | **Unused** — no TypeScript |

### Frontend dependency risks

| Risk | Detail |
|---|---|
| **Four declared, unused runtime packages** | `clsx`, `tailwind-merge`, `@supabase/ssr`, and `react-is` (indirect) ship nothing to the app. `@types/*` are devDependencies with no TypeScript to type |
| **Decorative dependency weight** | `three` + `@react-three/fiber` + `@react-three/drei` are the heaviest client dependency group in the project and render one animated sphere on the marketing page only. Removing them would remove a large share of the bundle for no product loss |
| **No `engines` field** | `package.json` declares no Node version, and no `.nvmrc`. Vite 8 requires a modern Node; a stale CI or developer Node fails at build time with an error that names neither the project nor the requirement |
| **Lockfile not used in CI** | Nothing runs `npm ci`; the lockfile is only honoured if a human uses it. That said, it *does* exist, so frontend resolution is at least reproducible when `npm ci` is invoked |
| **No `npm audit` gate** | No Dependabot, no `audit-ci`, no Snyk config |
| **Version "1.x" packages on fast-moving majors** | `lucide-react` at 1.77.0, `framer-motion` at 14.14.0, `react-router-dom` at 7.18.6 and Vite at 8.x are all recent majors; Vite 8 and React Router 7 have both shipped breaking changes within their lines |

---

## Internal Dependencies — Backend Modules

### Module dependency graph

```mermaid
flowchart TD
    main["main.py"] --> config["config.py"]
    main --> database["database.py"]
    main --> R1["routes/auth · workspaces"]
    main --> R2["routes/upload · feedback"]
    main --> R3["routes/analysis · trends · issues"]
    main --> R4["routes/recommendations · chatbot"]
    main --> R5["routes/integrations · reports"]

    R1 --> database
    R2 --> FP["services/file_processor"]
    R2 --> DS["services/data_store"]
    R2 --> database
    R3 --> DS
    R3 --> database
    R3 --> HA["services/historical_analysis"]
    R4 --> DS
    R4 --> CS["services/chatbot_service"]
    R5 --> DS
    R5 --> RG["services/report_generator"]

    FP --> PP["preprocessing"]
    FP --> SA["sentiment"]
    FP --> CC["categorization"]
    FP --> TE["topic_extraction"]
    FP --> PE["priority_engine"]
    FP --> ID["issue_detection"]
    FP --> RE["recommendation_engine"]

    ID --> PE
    CS --> HA
    DS --> FP
    config --> X["(pydantic-settings, dotenv)"]
```

Text fallback: `main.py` depends on `config` and `database` and on all eleven routers. The routers depend on `database`, on `data_store`, and on the specific services they need. `file_processor` is the single orchestrator, depending on seven analyser modules. `issue_detection` depends on `priority_engine`; `chatbot_service` depends on `historical_analysis`; and `data_store` depends back on `file_processor` — the one cycle in the graph.

### Dependency edges, in detail

| From | To | Kind | Note |
|---|---|---|---|
| all modules | `app.config.settings` | module singleton | every service and router reads settings indirectly |
| 9 routers | `app.database` (`get_db`, `is_supabase_connected`) | function import | the dual-store guard |
| 9 routers + `data_store` | `app.services.data_store` | module-level mutable state | the shared-state hub |
| `data_store` | `app.services.file_processor.FileProcessor` | class import | **cycle**: `file_processor` → analysers → (no return), but `data_store` → `file_processor` while routes import both |
| `file_processor` | `preprocessing`, `sentiment`, `categorization`, `topic_extraction`, `priority_engine`, `issue_detection`, `recommendation_engine` | class import | the pipeline |
| `issue_detection` | `priority_engine.PriorityEngine` | class import | recomputes cluster priority |
| `routes/chatbot` | `routes/analysis.fetch_records_and_meta` | function import | **layering inversion** — the only route→route edge |
| `chatbot_service` | `historical_analysis.HistoricalAnalyzer` | class import | comparison intent |
| `schemas/issues`, `schemas/recommendations` | `schemas/feedback.PriorityType` | enum import | shared vocabulary |
| `routes/issues`, `routes/recommendations` | `schemas/feedback.PriorityType` | enum import | response coercion |

### Coupling observations

1. **`data_store` is imported by 9 of 11 routers and by no service other than through routes.** It is the backend's real coupling point: any change to the shape of the four collections reaches every read path. It also means the store's contents are a de-facto schema, enforced only by the Pydantic response models that re-coerce them.
2. **Every analyser is imported directly, never injected.** `FileProcessor` hard-references seven classes; a route hard-references the services it needs. There is no interface, no registry, no factory. Substituting an implementation (a real embedding step, a different sentiment model) means editing the call site and every other call site.
3. **The one cycle is benign at import time but real in effect.** `data_store` imports `FileProcessor` to seed at module load, and `FileProcessor` imports the analysers. Python resolves this because `data_store` is imported after `file_processor` in practice; a different import order in a test would fail or silently skip seeding.
4. **Vocabulary is duplicated across layers rather than shared.** `DOMAIN_TAXONOMY` (10 categories), `CANONICAL_TOPIC_PATTERNS` (9 labels), and `ACTION_PLAYBOOK` (6 categories) are three independently maintained lists with no shared module, and `recommendation_engine` silently falls through to a generic action for the four categories it does not cover.

---

## Internal Dependencies — Frontend Modules

```mermaid
flowchart TD
    main["main.jsx"] --> App["App.jsx"]
    App --> AuthCtx["context/AuthContext"]
    App --> WsCtx["context/WorkspaceContext"]
    App --> Layout["layouts/DashboardLayout"]
    App --> Pages["pages/* (15)"]
    Layout --> Sidebar["components/Sidebar"]
    Layout --> Navbar["components/Navbar"]
    AuthCtx --> SupaClient["services/supabaseClient"]
    AuthCtx --> Api["services/api"]
    WsCtx --> Api
    WsCtx --> SupaClient
    Pages --> Api
    Pages --> AuthCtx
    Pages --> WsCtx
    Pages --> Components["recharts · lucide · framer-motion"]
    Landing["pages/Landing"] --> Canvas["components/Canvas3D"]
    Canvas --> Three["three · fiber · drei"]
```

Text fallback: `main.jsx` mounts `App`, which composes both contexts, the layout, and the pages. Both contexts depend on `services/api` and `services/supabaseClient`. Every page depends on `services/api` and on the workspace context; most also read the auth context. Only the landing page reaches the 3D components.

### Frontend coupling observations

1. **`WorkspaceContext` is the single provider of tenant state and imports `workspaceApi` without ever calling it.** Every page derives its request parameters from `currentWorkspace.id`, so the hard-coded seed list is structurally load-bearing: replacing it with a fetch changes every page's first render.
2. **Pages couple directly to `services/api` groups**, not to a hook or repository. Twelve pages import named API groups; two (`UploadDatasets`, `Reports`) bypass the abstraction with a raw client call and a hand-built URL respectively.
3. **`Analytics`-shaped duplication:** `Dashboard.jsx` and `TrendAnalysis.jsx` both consume trend data through different calls (`/trends/monthly` vs `/trends/compare`) and neither shares a formatting helper, so chart shape logic exists twice.
4. **No shared UI primitives.** Buttons, cards, badges, and tables are re-typed as Tailwind class strings in every page; there is no `components/ui/` layer. A visual change is an N-file edit.

---

## Cross-Package Contract

The SPA and the API share no generated artefacts — no OpenAPI client, no shared types, no shared schema file. The contract is:

| Direction | Mechanism | Enforced by |
|---|---|---|
| SPA → API | Hand-written Axios wrappers naming paths and query keys | Nothing. A path typo becomes a runtime 404 (`/upload/column-mapping`) |
| API → SPA | Pydantic `response_model` serialisation | FastAPI at runtime; the SPA indexes into the JSON by hand |
| SPA → Supabase | `@supabase/supabase-js` for auth, plus one `from('workspaces').insert` | Supabase's own API |
| Config | `VITE_API_BASE_URL` must equal `<api-host>/api` | Deployment documentation only |

### Known contract mismatches

| Mismatch | Evidence | Effect |
|---|---|---|
| Client calls a path the server does not define | `services/api.js:39` (`/upload/column-mapping`) vs `upload.py` | 404 on use; the manual column-mapping feature is unreachable |
| Client builds a download URL from a hard-coded host | `Reports.jsx:13` (`http://localhost:8000/api/reports/download/...`) | PDF/CSV export fails in the deployed environment; also bypasses `VITE_API_BASE_URL` and the auth interceptor |
| Eleven wrappers are defined and never called | `api.js` — `authApi` (3), `workspaceApi` (2), `analysisApi.getSentiments`, `chatbotApi.getConversations`, `integrationsApi` (2), `reportsApi.generate`, `uploadApi.mapColumns` | Dead client surface; the auth and workspace wrappers in particular describe an integration that never happened (the SPA talks to Supabase Auth directly and never fetches workspaces) |
| Server rejects a call the client makes correctly | `POST /api/workspaces` raises `NameError` | 500 if any client were wired to it |
| Token is sent but never verified | `api.js:13-19` vs the absence of any auth dependency | The bearer token is decorative |
| Upload success is reported in-body | `upload.py:137-148` | The client checks `res.status` implicitly via Axios only; a batch of failures still resolves |
| Server response fields the client ignores | `DetectedIssueResponse` has no `supporting_feedback_ids` despite the store keeping them | Traceability from issue to source record is lost at the boundary |

---

## External Services and Integrations

| Service | Protocol | Where | Auth | Failure mode |
|---|---|---|---|---|
| **Supabase PostgreSQL (PostgREST)** | HTTPS/JSON over `supabase-py` | `database.py` → 9 routers | Service-role or publishable key in `apikey` header | Client construction failure sets `supabase_client = None`; every consumer degrades to in-memory. Query failures inside `try/except` degrade per-call |
| **Supabase Auth** | HTTPS over `supabase-py` (server) and `@supabase/supabase-js` (browser) | `routes/auth.py`, `AuthContext.jsx` | Publishable key; email/password | Server: `400`/`401` re-raised. Browser: falls back to `demo_user` in localStorage when unconfigured |
| **Arbitrary public website** | HTTPS GET via `httpx` | `POST /api/integrations/crawl` | None | 10 s timeout; non-200 → `400` re-wrapped as `500`; no retry, no robots.txt, no allow-list |
| **Inbound webhook caller** (Zendesk, Intercom, custom) | HTTPS POST JSON | `POST /api/integrations/webhook/{api_key}` | **None enforced** — the path key is never checked | Any caller succeeds; writes to a fixed workspace |
| **NLTK corpus CDN** | HTTPS | `sentiment.py:9` at import | None | Silent fallback to keyword heuristic; no error to the operator |
| **LLM providers (Gemini / OpenAI)** | — | **Declared, never called** | Keys in settings | N/A. `LLM_PROVIDER`, `GEMINI_API_KEY`, `OPENAI_API_KEY` are read into `Settings` and referenced nowhere |
| **pgvector `match_feedback_records`** | SQL function | `supabase_schema.sql:287-322` | Inherits caller | **Never invoked** — no Python code references it, and no embedding is ever written, so it would return zero rows |
| **Render** | Platform | `render.yaml` | Blueprint connection | Free tier sleeps after 15 min; ~30 s cold start with no retry in the client |
| **Vercel** | Platform | `frontend/vercel.json` | Project settings | Static; no runtime dependency |

### Environment variable dependencies

| Variable | Read by | Required | Effect if absent |
|---|---|---|---|
| `PORT` | `config.py:13` | no (default 8000) | — |
| `ENVIRONMENT` | `config.py:12` | no (default `development`) | **If absent or `development`, CORS becomes `allow_origins=["*"]`** |
| `ALLOWED_ORIGINS` | `config.py:19` | no (localhost defaults) | Production browser calls blocked by CORS |
| `SUPABASE_URL` | `config.py:29` → `database.py:11` | for cloud mode | `supabase_client = None`; in-memory mode |
| `SUPABASE_KEY` | `config.py:30` | for cloud mode | as above |
| `SUPABASE_SERVICE_ROLE_KEY` | `config.py:31` | for RLS bypass | falls back to `SUPABASE_KEY`; RLS then applies |
| `SUPABASE_JWT_SECRET` | `config.py:32` | no | **Read and never used** — no JWT verification exists to fail |
| `LLM_PROVIDER`, `GEMINI_API_KEY`, `OPENAI_API_KEY` | `config.py:35-37` | no | **Unused** |
| `MAX_UPLOAD_SIZE_MB` | `config.py:40` | no (default 50) | **Unused** — no size limit is enforced anywhere |
| `STORAGE_BUCKET` | `.env.example:26` | no | **Not read by any code** |
| `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` | `supabaseClient.js:3-4` | for auth | `isSupabaseConfigured` false → demo mode |
| `VITE_API_BASE_URL` | `api.js:3` | for deployment | Falls back to `http://localhost:8000/api` |

`backend/.env` is present on disk (901 bytes, gitignored) and `frontend/.env` likewise (229 bytes, gitignored); both reportedly hold live values. Neither is committed, and both are excluded by `.gitignore` lines 15-18 while `.env.example` is whitelisted.

---

## Dependency Health Summary

| Dimension | Rating | Basis |
|---|---|---|
| **Backend pinning** | Poor | floors only, no lockfile, local and Render run different Python minors |
| **Frontend pinning** | Good | `package-lock.json` v3 present and coherent |
| **Backend necessity** | Fair | 16 of 16 packages are declared; `numpy` and `scikit-learn` have no functional consumer |
| **Frontend necessity** | Fair | 4 of 16 runtime packages have no import; 2 of 8 devDependencies serve unadopted TypeScript |
| **Internal cohesion** | Fair | clean route→service→analyser direction, undermined by one cycle through `data_store` and one route→route import |
| **Coupling risk** | High | shared mutable module state is imported by 9 routers; direct class references leave no substitution seam |
| **Contract integrity** | Poor | no generated client, one dead path, one hard-coded host, eleven unused wrappers, one 500-only endpoint |
| **Outbound service risk** | High | unauthenticated webhook writes into a fixed tenant; unrestricted outbound scrape; import-time CDN fetch |
| **Supply-chain monitoring** | Absent | no audit tool, no Dependabot, no SBOM |
