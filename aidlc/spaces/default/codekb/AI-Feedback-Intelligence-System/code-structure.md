# Code Structure

## Repository Layout

```
AI Feedback Intelligence System/           repository root, also the deployment root for render.yaml
├── backend/                                Python application (deployed to Render, rootDir: backend)
│   ├── app/
│   │   ├── main.py                         FastAPI app construction, CORS, 11 router mounts, 2 probes
│   │   ├── config.py                       pydantic-settings BaseSettings singleton
│   │   ├── database.py                     Supabase client construction, get_db(), is_supabase_connected()
│   │   ├── routes/                         11 HTTP router modules
│   │   ├── schemas/                        8 Pydantic validation modules
│   │   └── services/                       13 algorithm / store modules
│   ├── database/
│   │   ├── supabase_schema.sql             DDL: extensions, 7 enums, 11 tables, 18 indexes, 1 RPC, RLS, trigger
│   │   └── grant_permissions.sql           role grants for postgres / service_role / authenticated / anon
│   ├── sample_data/
│   │   ├── generate_samples.py             generator for the three demonstration cohorts
│   │   ├── September_Feedback.csv          50 rows, header: date, feedback_text, rating, category, department
│   │   ├── October_Feedback.xlsx           47 rows, header: submission_date, comment, stars, category, department
│   │   └── November_Feedback.csv           45 rows, header: date, feedback, rating, category, department
│   ├── requirements.txt                    16 unpinned-floor dependencies
│   ├── .env.example                        documented environment contract
│   ├── .env                                present on disk, gitignored
│   └── venv/                               local virtualenv, gitignored
├── frontend/                               React SPA (deployed to Vercel)
│   ├── src/
│   │   ├── main.jsx                        createRoot + StrictMode
│   │   ├── App.jsx                         AuthProvider > WorkspaceProvider > BrowserRouter > routes
│   │   ├── index.css                       Tailwind layers + custom utilities
│   │   ├── App.css                         leftover Vite template styles
│   │   ├── components/                     Canvas3D, Navbar, Sidebar
│   │   ├── context/                        AuthContext, WorkspaceContext
│   │   ├── layouts/                        DashboardLayout (Sidebar + Navbar + Outlet)
│   │   ├── pages/                          15 route-level pages
│   │   ├── services/                       api.js (Axios), supabaseClient.js
│   │   └── assets/                         hero.png, react.svg, vite.svg
│   ├── public/                             favicon.svg, icons.svg
│   ├── index.html · vite.config.js · postcss.config.js · tailwind.config.js · .oxlintrc.json
│   ├── vercel.json                         SPA rewrite
│   ├── package.json · package-lock.json · .env.example
│   └── node_modules/                       gitignored
├── README.md                               139 lines: purpose, stack, tree, setup, demo script
├── DEPLOY.md                               73 lines: two-host split, Render blueprint, env matrix
├── Blueprint.html                          static design document (21 KB, no runtime role)
├── render.yaml                             Render Blueprint: one Python web service
├── start_all.ps1 / start_backend.ps1 / start_backend.bat / start_frontend.ps1 / start_frontend.bat
├── .gitignore
└── AGENTS.md, opencode.json, skills-lock.json    AI-DLC harness files, not application code
```

Code volume: **2,572 lines** of project Python under `backend/app/`, **3,259 lines** of JS/JSX under `frontend/src/`.

## Backend Package Organisation

`backend.app` is a flat three-package layout with no nesting beyond one level. There is no domain aggregation: no `app/feedback/`, no `app/issues/`. A new resource means a new file in `routes/` plus a file in `schemas/` plus any algorithm in `services/`.

### `app/` — composition root

| File | Lines | Responsibility |
|---|---|---|
| `main.py` | 83 | Instantiate `FastAPI` with title/version/OpenAPI paths, register `CORSMiddleware`, include eleven routers under `/api`, define `GET /health` + `GET /api/health` + `GET /`, and a `__main__` Uvicorn entry |
| `config.py` | 46 | One `Settings(BaseSettings)` singleton: app name/version, environment, port, CORS list, four Supabase keys, three LLM keys, upload limit. `ALLOWED_ORIGINS` is deliberately `str` with a parsed `allowed_origins` property, with an inline comment explaining that a `List[str]` field makes pydantic-settings attempt JSON decoding and fail at import |
| `database.py` | 34 | Module-level `supabase_client` created inside `try` at import; `get_db()` returns it or `None`; `is_supabase_connected()` reports the state. Chooses `SUPABASE_SERVICE_ROLE_KEY` over `SUPABASE_KEY` when both exist |
| `__init__.py` | 4 | Docstring + `__version__` |

### `app/routes/` — HTTP layer (11 modules, 31 handlers)

| Module | Handlers | Prefix | Persistence used |
|---|---|---|---|
| `auth.py` | 3 | `/api/auth` | Supabase Auth, with a hard-coded mock fallback |
| `workspaces.py` | 2 | `/api/workspaces` | Supabase table read, mock list fallback |
| `upload.py` | 4 | `/api/upload` | Both stores |
| `feedback.py` | 2 | `/api/feedback` | In-memory write always, Supabase insert best-effort |
| `analysis.py` | 3 | `/api/analysis` | Supabase preferred, in-memory fallback; exports `fetch_records_and_meta` |
| `trends.py` | 2 | `/api/trends` | `/monthly` prefers Supabase; `/compare` reads in-memory only |
| `issues.py` | 2 | `/api/issues` | GET prefers Supabase; PATCH is in-memory only |
| `recommendations.py` | 2 | `/api/recommendations` | In-memory only |
| `chatbot.py` | 2 | `/api/chatbot` | Delegates to `analysis.fetch_records_and_meta` |
| `integrations.py` | 4 | `/api/integrations` | Module-level `INTEGRATIONS_STORE` list; scraped/webhooked records go to `RECORDS_STORE` |
| `reports.py` | 2 | `/api/reports` | In-memory only |

Every module follows the same shape: `router = APIRouter(prefix=..., tags=[...])`, `@router.<verb>` decorated `async def`, `get_db()` + `is_supabase_connected()` guard, `try/except` around the cloud call, fallback to a module-level store, then construction of a Pydantic response model.

### `app/schemas/` — validation contracts (8 modules)

Pydantic v2 `BaseModel` plus `str, Enum` types, one module per resource, importing `PriorityType` across modules where shared (`issues.py`, `recommendations.py`). Six enums exist: `UserRole`, `SentimentType`, `PriorityType`, `IssueStatus`, `RecommendationStatus`, `JobStatus`, `IntegrationType` (seven counting `IntegrationStatus`-free set). Request models carry `Field(...)` constraints (`min_length`, `ge`, `le`); response models are plain field lists.

The schemas double as the OpenAPI contract served at `/docs` and `/redoc`.

### `app/services/` — algorithms and stores (13 modules)

| Module | Class | Kind | Notes |
|---|---|---|---|
| `data_store.py` | — | State | Four module-level collections plus `init_default_samples_if_empty()`, invoked at import |
| `preprocessing.py` | `TextPreprocessor` | Utility | `clean_text`, `is_valid_feedback`, `detect_duplicates` — all `@staticmethod` |
| `sentiment.py` | `SentimentAnalyzer` | Algorithm | Module-level VADER init inside `try`, keyword fallback, rating recalibration |
| `categorization.py` | `CategoryClassifier` | Algorithm | Module-level `DOMAIN_TAXONOMY` dict, 10 domains, word-boundary regex scoring |
| `topic_extraction.py` | `TopicExtractor` | Algorithm | 9 canonical regex→label pairs, then a first-words heuristic |
| `priority_engine.py` | `PriorityEngine` | Algorithm | Two module-level trigger pattern lists, weighted sum → band |
| `file_processor.py` | `FileProcessor` | Orchestrator | Column detection, dataframe read, row loop, clustering, recommendation |
| `issue_detection.py` | `IssueDetector` | Algorithm | Group by `category::topic`, MD5 identity, five hard-coded title phrases |
| `recommendation_engine.py` | `RecommendationEngine` | Algorithm | `ACTION_PLAYBOOK` dict, six categories + generic default |
| `historical_analysis.py` | `HistoricalAnalyzer` | Algorithm | Two-cohort comparison, category counters, trajectory thresholds |
| `chatbot_service.py` | `ChatbotService` | Algorithm | Five intent branches, markdown formatting |
| `report_generator.py` | `ReportGenerator` | Algorithm | ReportLab `SimpleDocTemplate` composition; CSV writer |

Two consistent conventions: every analyser is a class exposing `@staticmethod` (or `@classmethod` for `FileProcessor.process_dataset`) — the classes are namespaces, never instantiated and holding no state; and all tunable knowledge lives in module-level constants (`DOMAIN_TAXONOMY`, `CANONICAL_TOPIC_PATTERNS`, `CRITICAL_TRIGGERS`, `HIGH_SEVERITY_TRIGGERS`, `ACTION_PLAYBOOK`, `FEEDBACK_PATTERNS`, `DATE_PATTERNS`, `RATING_PATTERNS`, `CATEGORY_PATTERNS`, `CUSTOMER_PATTERNS`).

## Frontend Package Organisation

`frontend/src` follows the conventional Vite-React feature layout with one deviation: there is no `hooks/`, `utils/`, or `types/` directory, and no component co-location — all 15 pages sit flat in `pages/`.

### Entry and routing

`main.jsx` mounts `<App/>` in `StrictMode`. `App.jsx` nests three providers — `AuthProvider` → `WorkspaceProvider` → `BrowserRouter` — then declares 18 routes: three public (`/`, `/login`, `/register`), one protected layout at `/dashboard` with 12 nested children rendered through `DashboardLayout`'s `<Outlet/>`, and a `*` catch-all redirecting to `/`.

`ProtectedRoute` (`App.jsx:23-40`) gates on `useAuth()`: a spinner while `loading`, a redirect to `/login` when `user` is falsy, else `children`. Protection is therefore purely client-side.

### Contexts

| Context | State | Persistence |
|---|---|---|
| `AuthContext` | `user`, `session`, `loading`; actions `login`, `register`, `logout` | Supabase session when configured, `localStorage.demo_user` otherwise. Also mirrors the access token to `localStorage.supabase_auth_token` |
| `WorkspaceContext` | `workspaces` (3 hard-coded seeds), `currentWorkspace`, `members` (4 hard-coded seeds) | `localStorage.active_workspace_id` for the selection; member and workspace mutations are React state only, with one best-effort `supabase.from('workspaces').insert` |

No workspace or member list is ever fetched from the API. `workspaceApi.list` exists in `services/api.js` and is never called.

### Services

`services/api.js` builds one Axios instance with `baseURL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'`, a request interceptor attaching the stored bearer token, and nine grouped exports (`authApi`, `workspaceApi`, `uploadApi`, `feedbackApi`, `analysisApi`, `trendsApi`, `issuesApi`, `recommendationsApi`, `chatbotApi`, `integrationsApi`, `reportsApi` — eleven groups). `services/supabaseClient.js` returns a real client or, when the URL/key are absent or still placeholders, a hand-written stub object implementing the subset of `auth` and `from` the app touches, so the UI cannot crash on a missing `.env`.

### Components and layouts

Three components plus one layout: `Sidebar` (fixed 256 px dark rail with the workspace selector, a 12-item `NAV_ITEMS` array, and a create-workspace modal), `Navbar` (breadcrumb-style workspace/role indicator, direct-feedback shortcut, profile menu with logout), `Canvas3D` (React Three Fiber scene: a distorted emissive sphere in a `Float`, two counter-rotating tori, `OrbitControls`), and `DashboardLayout` (`flex` shell, `Sidebar`, offset main column, `Navbar`, `max-w-7xl` `<Outlet/>`).

### Pages

| Page | Lines | Data source | Role |
|---|---|---|---|
| `Landing.jsx` | ~14.4 KB | none | Marketing: hero, 3D visual, four-step pipeline, feature grid, ingestion methods, preview |
| `Login.jsx` | 4.2 KB | `useAuth` | Email/password via Supabase or demo fallback |
| `Register.jsx` | 5.8 KB | `useAuth` | Sign-up with full name + company |
| `Dashboard.jsx` | ~21.7 KB | 4 API calls in `Promise.all` | KPIs, sentiment pie, category bar, monthly line, top complaints |
| `FeedbackCollection.jsx` | 5.8 KB | `feedbackApi.submit` | Single-record intake form |
| `UploadDatasets.jsx` | 9.0 KB | `uploadApi.uploadFiles`, raw `api.post('/upload/load-samples')` | Drag-drop batch upload, cohort tag, demo loader |
| `Integrations.jsx` | 6.7 KB | none | Three-tab UI (URL / webhook / embed); no handlers wired |
| `FeedbackAnalysis.jsx` | 8.2 KB | `feedbackApi.list` | Filterable record explorer |
| `IssueDetection.jsx` | 7.4 KB | `issuesApi.list` / `.update` | Issue cards with status and action-note editing |
| `TrendAnalysis.jsx` | 7.2 KB | `trendsApi.compareDatasets` | Sep-vs-Nov comparison with fallback chart data |
| `Recommendations.jsx` | 4.8 KB | `recommendationsApi.list` / `.update` | Recommendation queue with accept/reject |
| `Chatbot.jsx` | 6.2 KB | `chatbotApi.query` | Message thread, suggested prompts, citations |
| `Reports.jsx` | 4.4 KB | none (direct `document.createElement('a')`) | Report type + format picker, triggers download |
| `DatasetHistory.jsx` | 3.8 KB | `uploadApi.getDatasets` | Prior cohort archive |
| `Settings.jsx` | ~12.9 KB | `useWorkspace`, `useAuth` | Member invite/role/remove tabs, workspace rename, DB info |

## File Classification

| Category | Count | Files |
|---|---|---|
| **Controller/Handler** | 11 | `backend/app/routes/*.py` |
| **Model/Entity** | 8 | `backend/app/schemas/*.py` |
| **Service/UseCase** | 12 | `backend/app/services/*.py` except `data_store.py` |
| **State/Repository** | 1 | `backend/app/services/data_store.py` (in-memory collections) |
| **Configuration** | 8 | `backend/app/config.py`, `backend/app/database.py`, `frontend/vite.config.js`, `frontend/tailwind.config.js`, `frontend/postcss.config.js`, `frontend/.oxlintrc.json`, `frontend/vercel.json`, `render.yaml` |
| **Middleware** | 0 | none — CORS is registered inline in `main.py` |
| **Migration** | 2 | `backend/database/supabase_schema.sql`, `backend/database/grant_permissions.sql` (hand-applied, not a migration chain) |
| **Test** | 0 | none |
| **Utility/Helper** | 5 | `frontend/src/services/api.js`, `frontend/src/services/supabaseClient.js`, `backend/sample_data/generate_samples.py`, `start_*.ps1`, `start_*.bat` |
| **Static/Asset** | 6 | `frontend/src/index.css`, `frontend/src/App.css`, `frontend/src/assets/*`, `frontend/public/*` |
| **View/Component** | 18 | `frontend/src/pages/*` (15), `frontend/src/components/*` (3) |
| **Layout/Provider** | 3 | `frontend/src/layouts/DashboardLayout.jsx`, `frontend/src/context/AuthContext.jsx`, `frontend/src/context/WorkspaceContext.jsx` |
| **Documentation** | 3 | `README.md`, `DEPLOY.md`, `Blueprint.html` |

## Code Patterns

### Backend patterns in use

1. **Router-per-resource registration.** Every router is created at module scope and mounted in `main.py` with a shared `/api` prefix. Adding a resource is one import plus one `include_router` line.

2. **Dual-store guard.** The recurring idiom, present in nine of eleven routers:
   ```python
   db = get_db()
   if is_supabase_connected() and db:
       try:
           res = db.table("...").select("*").eq("workspace_id", workspace_id).execute()
           if res.data:
               return <shape from res.data>
       except Exception:
           pass
   return <shape from in-memory store>
   ```
   The pattern is also the source of the read asymmetry: the `if res.data:` guard means an *empty* cloud result falls through to the local store, and some routers omit the local fallback entirely (recommendations, reports).

3. **Enum-at-the-boundary.** Pydantic `str, Enum` types normalise both directions: incoming strings are coerced to enums by FastAPI, and outgoing records call `PriorityType(r["priority"])` / `SentimentType(r["sentiment"])` to validate store contents before responding. This is what makes the generic dicts in the two stores safe to serialise.

4. **Namespace classes with static methods.** Every analyser is `class X: @staticmethod def f(...)`. Nothing is instantiated, nothing is injected, nothing is configured per call. The consequence is easy testing (pure functions) and hard substitution (call sites reference classes directly, so any change reaches every caller).

5. **Knowledge-as-constants.** All domain tuning is a module-level literal — a `dict` of category→keywords, a list of `(regex, label)` tuples, a list of trigger regexes, a playbook dict, or a list of header patterns. Tuning the product means editing source and redeploying; there is no config file, no database-driven taxonomy, and no admin UI for it.

6. **Deterministic identity by hashing.** `hashlib.md5(f"{workspace_id}:{title}".encode()).hexdigest()[:8]` for issues; `f"rec-{issue_id[4:]}"` for the paired recommendation; `f"ds-{int(ts)}-{filename_with_underscores}"` for datasets; `f"fb-{dataset_id}-{row_index}"` for records. Datasets and records use timestamps and row indexes, so they are *not* stable across re-uploads — only issues and recommendations are, which is exactly where the resolution-status guarantee lives.

7. **`async def` handlers around blocking I/O.** Every handler is declared `async` but performs synchronous PostgREST calls, synchronous pandas parsing, and in the scrape case an `async` `httpx` call. The single genuine async boundary is `integrations.crawl_website_feedback`; the rest block the event loop for the duration of the work. For a demo-scale workload this is invisible; for concurrent uploads it serialises.

8. **Broad exception containment with silent fallback.** `except Exception: pass` (cloud read failure), `except Exception: continue` (row-level parse failure), `except Exception as e: logger.warning(...)` (cloud write failure), `except UnicodeDecodeError` (encoding fallback). The consistent intent is never to fail a request; the consistent cost is that failures leave no trace a caller can see.

### Frontend patterns in use

1. **Context-as-store.** Two `createContext` providers hold all shared state; pages read through `useAuth()` / `useWorkspace()`. No Redux, Zustand, or React Query — data fetching is `useEffect` + `useState` inside each page, repeated per page.

2. **Effect-on-workspace-change.** The standard page data hook:
   ```jsx
   const fetchX = async () => { setLoading(true); try { const res = await xApi.list(...); setData(res.data || []) } catch (err) { console.error(err) } finally { setLoading(false) } };
   useEffect(() => { fetchX() }, [currentWorkspace]);
   ```
   Dependency arrays range from `[currentWorkspace]` (object identity) to `[currentWorkspace?.id, timeRange]` (primitive), so reload-on-switch behaviour differs page to page.

3. **Grouped API namespaces with one Axios instance.** All HTTP goes through eleven exported objects in `services/api.js`, each a thin verb wrapper. Two exceptions bypass it: `UploadDatasets.jsx:57` imports the default client to post `/upload/load-samples`, and `Reports.jsx:13` bypasses Axios entirely with a hard-coded URL.

4. **Optimistic local state on mutation.** Issue and recommendation updates call the API then patch local state with `setIssues(issues.map(i => i.id === id ? {...i, status} : i))`. The server response is discarded, so the UI never re-reads what the API actually persisted.

5. **Inline Tailwind with a brand palette.** No CSS modules, no styled-components; a `brand` (violet 50-950) and `navy` scale plus `glass`, `premium`, and `glow` shadows are declared in `tailwind.config.js:10-37`. Dark mode is class-based (`darkMode: 'class'`) and every page ships both palettes.

6. **Static fallback data in render.** Where a fetch might fail, pages embed literal chart data: `TrendAnalysis.jsx:34-39` supplies a four-category Sep/Nov series, and `Dashboard.jsx` seeds every KPI at `0`. The trend fallback is real numbers from the demo narrative, so a failed fetch renders a plausible chart that is not the user's data.

7. **Guard-before-map rendering.** Lists render with `issues.map(...)` without a length check in `IssueDetection.jsx`, while `Dashboard.jsx` and others guard with `loading` / `error` / length branches. Empty-state handling is inconsistent across pages.

## Naming Conventions

- Python: `snake_case` functions and variables, `PascalCase` classes, `UPPER_SNAKE` module constants, `_private` for internals (none present). Route handlers are verb-first (`list_issues`, `get_overview_statistics`, `update_recommendation`).
- SQL: `snake_case` tables and columns, `idx_<table>_<column>` indexes, `*_enum` types, `public.` schema qualification throughout.
- JavaScript: `camelCase` values, `PascalCase` components and pages (file name matches component name), `SCREAMING_SNAKE` module constants (`NAV_ITEMS`, `INITIAL_WORKSPACES`, `INITIAL_MEMBERS`).
- Identifiers: prefixed literals serve as readable ids across store and database — `ws-`, `ds-`, `fb-`, `iss-`, `rec-`, `int-`, `conv-`, `rep-`. The prefix scheme is documented in `README.md:119` and is why the in-memory engine and Postgres can share identifiers (all app-generated primary keys are `TEXT`; only auth-linked columns are `UUID`).

## Cross-Cutting Structure Concerns

1. **Shared mutable global state is the architectural centre of gravity.** Four module-level lists in `data_store.py` are read and mutated by nine route modules. Nothing scopes them, nothing resets them, nothing locks them. Any concurrency work, any test isolation work, and any multi-worker deployment (`uvicorn --workers n`) changes their behaviour.

2. **Import-time side effects.** `data_store.py:48` calls `init_default_samples_if_empty()` at module import; `sentiment.py:8-14` calls `nltk.download('vader_lexicon', quiet=True)` at import; `database.py:10-20` constructs the Supabase client at import. Importing `app.services.data_store` parses three data files with pandas. This makes startup slow (~1–3 s), makes any import of the package observable, and means tests cannot import a module without triggering ingestion.

3. **Route-to-route import.** `routes/chatbot.py:7` imports `fetch_records_and_meta` from `routes/analysis.py`. It is the only layering inversion in the backend and the signal that the shared read helper belongs in a service.

4. **Vocabulary drift between layers.** `services/topic_extraction.py` labels topics "Wi-Fi & Connectivity"; `services/categorization.py` labels categories "Infrastructure"; `ACTION_PLAYBOOK` in `recommendation_engine.py` keys on categories but includes "Technical Issues" while `DOMAIN_TAXONOMY` also has "Transportation", "Events", "Pricing", "Management" — for which no playbook entry exists and the generic default fires. The ten categories, six playbook entries, and nine topic labels are three independently maintained vocabularies with no shared source.

5. **Duplicated sample-loading logic.** `routes/upload.py:184-221` and `services/data_store.py:11-45` both resolve `sample_data/*` paths (with different orderings) and both call `FileProcessor.process_dataset` with the same three filenames and periods.
