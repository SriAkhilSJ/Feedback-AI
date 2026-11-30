# Technology Stack

## Summary

| Layer | Choice | Declared | Resolved locally |
|---|---|---|---|
| Frontend runtime | React 19 + React DOM | `^19.3.1` | 19.3.1 |
| Frontend build | Vite 8 + `@vitejs/plugin-react` | `^8.3.6` / `^6.1.2` | 8.3.8 / 6.3.0 |
| Frontend routing | React Router DOM | `^7.18.6` | 7.18.6 |
| Frontend styling | Tailwind CSS 3 + PostCSS + Autoprefixer | `^3.4.19` / `^8.5.33` / `^10.7.0` | 3.4.19 / 8.5.33 / 10.7.0 |
| Frontend charts | Recharts | `^3.11.0` | 3.11.0 |
| Frontend 3D | Three.js + React Three Fiber + Drei | `^0.187.0` / `^9.8.2` / `^10.7.9` | 0.187.0 / 9.8.2 / 10.7.9 |
| Frontend motion | Framer Motion | `^14.14.0` | 14.14.0 |
| Frontend icons | Lucide React | `^1.77.0` | 1.77.0 |
| Frontend HTTP | Axios | `^1.21.1` | 1.21.1 |
| Frontend auth | `@supabase/supabase-js` (+ `@supabase/ssr` present, unused) | `^2.119.2` / `^0.12.7` | 2.119.2 / 0.12.7 |
| Frontend lint | Oxlint | `^1.90.0` | 1.94.0 |
| Backend language | Python | `3.10+` (README), `3.11.9` (Render) | 3.10.9 (local venv) |
| Backend framework | FastAPI | `>=0.110.0` | 0.162.5 |
| ASGI server | Uvicorn (standard extras) | `>=0.28.0` | 0.54.0 |
| Validation | Pydantic v2 + pydantic-settings | `>=2.6.0` / `>=2.2.0` | 2.14.4 / 2.15.0 |
| Data access | `supabase` Python client (PostgREST) | `>=2.3.0` | 2.33.0 |
| Tabular data | pandas + openpyxl + numpy | `>=2.2.0` / `>=3.1.2` / `>=1.26.0` | 2.3.3 / 3.1.5 / 2.2.6 |
| NLP | NLTK (VADER) | `>=3.8.1` | 3.10.4 |
| ML toolkit | scikit-learn | `>=1.4.0` | 1.7.2 |
| PDF | ReportLab | `>=4.1.0` | 5.1.0 |
| Scraping | httpx + BeautifulSoup4 | `>=0.27.0` / `>=4.12.0` | 0.28.1 / 4.15.0 |
| Multipart | python-multipart | `>=0.0.9` | 0.0.32 |
| Env loading | python-dotenv | `>=1.0.0` | 1.2.4 |
| Email validation | email-validator | `>=2.1.0` | 2.4.0 |
| Database | Supabase (hosted PostgreSQL 15+) + pgvector | managed | not locally verifiable |
| Frontend host | Vercel (static, SPA rewrite) | `vercel.json` | — |
| Backend host | Render free web service | `render.yaml` | — |

"Resolved locally" is read from `frontend/package-lock.json` (lockfile v3) and `backend/venv/Lib/site-packages/*.dist-info`. The Python set is **not** reproducible: `requirements.txt` declares only lower bounds.

## Languages

| Language | Where | Volume | Notes |
|---|---|---|---|
| Python | `backend/` | 2,572 lines across 33 modules (+ 2 SQL files, 1 generator script) | No type-checker, linter, or formatter configured. Type hints are used on signatures and return annotations throughout but are not enforced |
| JavaScript (JSX) | `frontend/src/` | 3,259 lines across 40 files | Plain `.jsx`/`.js` — **no TypeScript**, no `tsconfig.json`, no `checkJs`. `@types/react` and `@types/react-dom` are installed as devDependencies but unused without TS |
| SQL | `backend/database/` | 486 + 23 lines | PostgreSQL DDL, PL/pgSQL functions, RLS policies, one trigger |
| CSS | `frontend/src/*.css`, `tailwind.config.js` | ~4 KB hand-written + utilities | Tailwind `@layer` directives and custom classes; `App.css` is unused Vite template CSS |
| PowerShell / Batch | repository root | 5 scripts | Local launcher convenience (`start_*.ps1`, `start_*.bat`) |
| HTML | `frontend/index.html`, `Blueprint.html` | 13 lines + 21 KB | `Blueprint.html` is a static design document with no runtime role |

## Backend Stack Detail

### Web framework — FastAPI 0.162.5

Chosen for automatic OpenAPI generation (`/docs`, `/redoc` are on by default and unauthenticated), Pydantic-native request/response validation, and `async def` handler support. The codebase uses the framework's basics only:

- `APIRouter(prefix=..., tags=[...])` per resource, mounted with a shared `/api` prefix.
- `response_model=` on list endpoints to coerce store dicts into typed responses.
- `Form(...)`, `File(...)`, `UploadFile` for multipart ingestion.
- `HTTPException` for errors.
- **Not used:** dependency injection (`Depends` appears only in an unused import in `auth.py:1`), `BackgroundTasks` (imported in `upload.py:3`, never scheduled), lifespan handlers, `Request`/`Response` middleware customization, `HTTPBearer`/`OAuth2PasswordBearer` security schemes, response serializers, or CORS per-route.

The effective request path is: `CORSMiddleware` → handler. No dependency runs in between.

### Settings — pydantic-settings 2.15.0

One `Settings(BaseSettings)` class in `config.py` reading `os.getenv` inside field defaults with `case_sensitive = True` and `extra = "ignore"`, and `python-dotenv`'s `load_dotenv()` called at import so a local `.env` populates `os.environ` before the class body evaluates. The `ALLOWED_ORIGINS` field is deliberately `str` plus a parsed `allowed_origins` property, with an inline comment recording the failure mode that motivated it (a `list[str]` field makes pydantic-settings JSON-decode the env var and raise at import). `SUPABASE_JWT_SECRET`, `MAX_UPLOAD_SIZE_MB`, `STORAGE_BUCKET`, `LLM_PROVIDER`, `GEMINI_API_KEY`, and `OPENAI_API_KEY` are declared and never read by logic.

### ASGI server — Uvicorn 0.54.0 (`[standard]` extras)

Started as `uvicorn app.main:app --host 0.0.0.0 --port $PORT` on Render (`render.yaml:8`) and with `--reload` locally. No worker count is configured, so the process is single-worker — a fact the in-memory store depends on for correctness.

### Data access — supabase 2.33.0 (PostgREST 2.33.0)

The only database client. Every query is a PostgREST builder chain (`db.table("x").select("*").eq("col", v).execute()`), so the application never holds a connection, never writes SQL, and cannot express a join or a transaction. Bulk writes use `.insert(list)` and `.upsert(list, on_conflict="id", ignore_duplicates=True)`. There is no connection pool to tune because there is no connection.

Three consequences follow from this choice:

1. **Aggregation happens in Python.** Counting sentiment, grouping by category, and computing monthly series are all done by iterating fetched rows (`analysis.py`, `trends.py`). A large workspace transfers every row to the app per request.
2. **No transactional boundary.** `POST /api/upload/files` performs four independent HTTP calls; a failure at call three leaves calls one and two committed.
3. **RLS is bypassable by design.** The client is built with the service-role key when present, which skips the policies.

### NLP — NLTK 3.10.4 (VADER) with a hand-written fallback

`sentiment.py` downloads the `vader_lexicon` corpus at import inside a `try`, then constructs `SentimentIntensityAnalyzer`. If either step fails it sets `vader_analyzer = None` and switches to a 9-word positive / 10-word negative substring count. Compound scores are rounded to four decimals and classified at ±0.05. Category classification and topic extraction are **not** NLTK — they are `re`-based keyword and pattern tables.

### ML — scikit-learn 1.7.2 (imported, never invoked)

`topic_extraction.py:3` imports `TfidfVectorizer`; no line constructs or calls it. The extraction that actually runs is a canonical-regex match followed by a first-words heuristic. `scikit-learn` pulls `scipy` and a large native wheel set into the deployment — a material share of the ~317 MB bundle that forced the Vercel→Render split (`DEPLOY.md:3-5`) — for zero functional value.

### Tabular data — pandas 2.3.3 + openpyxl 3.1.5 + numpy 2.2.6

`pandas` handles the whole ingestion read path: `read_csv` with UTF-8 then Latin-1 fallback, `read_excel` with `engine='openpyxl'` for `.xlsx`, `df.iterrows()` for the row loop, and `df[c].dtype == 'object'` / `.astype(str).str.len().mean()` for column inference. `numpy` is present only as a pandas/scikit-learn transitive requirement — no project file imports it.

### Reporting — ReportLab 5.1.0

`SimpleDocTemplate` with letter pages, 36 pt margins, four derived `ParagraphStyle`s, two `Table`s with `TableStyle` grids and hex colours, and `Paragraph`/`Spacer` flowables. CSV export uses the standard library's `csv` writer over an `io.StringIO`. Free-text is interpolated into ReportLab markup without escaping.

### Scraping — httpx 0.28.1 + BeautifulSoup4 4.15.0

The only genuinely asynchronous I/O in the backend: `async with httpx.AsyncClient(timeout=10.0, follow_redirects=True)`. BeautifulSoup parses `html.parser` and selects by tag + class regex. No robots.txt check, no rate limiting, no domain allow-list, no SSRF guard — the URL is entirely operator-supplied.

### Validation — Pydantic 2.14.4 + email-validator 2.4.0

Request models use `Field(...)` constraints (min/max length, integer ranges) and `EmailStr`; response models are plain field lists with defaults. Seven `str, Enum` types provide the closed vocabularies. `model_config`/`ConfigDict` is not used beyond the settings class's legacy `class Config`.

## Frontend Stack Detail

### Runtime — React 19.3.1

Function components and hooks only; no class components anywhere. `<StrictMode>` is enabled in `main.jsx`, which double-invokes effects in development — visible as duplicate fetches on mount. React 19-era APIs in use are limited to `createRoot`; no `use()`, no Server Components, no `<Suspense>` boundaries, and no error boundaries.

### Build — Vite 8.3.8

`vite.config.js` is seven lines: the React plugin and nothing else. No path aliases, no proxy, no manual chunks, no environment prefix override, no build target. `@vitejs/plugin-react` 6.3.0 uses Oxc for the transform. Scripts: `dev`, `build`, `lint` (`oxlint`), `preview`.

### Routing — React Router DOM 7.18.6

`BrowserRouter` with declarative `<Routes>`/`<Route>` and one nested layout route with `<Outlet/>`. Uses `useNavigate` and `NavLink`. No loaders, no actions, no `createBrowserRouter`, no lazy routes — the whole SPA is one bundle.

### Styling — Tailwind CSS 3.4.19

Utility-first with a `brand` (violet 50–950) and `navy` (800–950) palette, three custom shadows (`glass`, `premium`, `glow`), two animations (`float`, `pulse-slow`), an Inter-first font stack, and class-based dark mode. `index.css` adds `@layer base` body styling plus hand-written utilities (`.glass-panel`, `.glass-panel-dark`, `.gradient-border`) and webkit scrollbar rules. Tailwind 3 — not 4 — so configuration lives in `tailwind.config.js` and content globs are `./index.html` + `./src/**/*.{js,ts,jsx,tsx}`.

### Charts — Recharts 3.11.0

`ResponsiveContainer` wrapping `PieChart`/`Pie`/`Cell` (sentiment donut), `BarChart`/`Bar` (category distribution, cohort comparison), and `LineChart`/`Line` (monthly trend), with `XAxis`, `YAxis`, `CartesianGrid`, `Tooltip`, `Legend`.

### 3D — three 0.187.0 + @react-three/fiber 9.8.2 + @react-three/drei 10.7.9

One scene in `Canvas3D.jsx`: a `Sphere` with `MeshDistortMaterial`, two `torusGeometry` rings driven by `useFrame`, `Float` for ambient motion, and `OrbitControls`. Rendered only on the landing page. This trio is the single largest client dependency by bundle weight and serves a decorative purpose.

### Motion and icons — Framer Motion 14.14.0, Lucide React 1.77.0

Framer Motion is imported in the landing page for entrance transitions; Lucide supplies every icon across 18 files. Both are tree-shaken by Vite's default Rollup setup.

### HTTP — Axios 1.21.1

One `axios.create` instance — no retry, no timeout, no response interceptor, no cancellation. Failures surface as rejected promises that each page handles with `console.error` (plus an `alert` on upload).

### Auth client — @supabase/supabase-js 2.119.2

Used for `auth.getSession`, `auth.onAuthStateChange`, `auth.signInWithPassword`, `auth.signUp`, `auth.signOut`, and one `from('workspaces').insert`. The browser holds only the publishable key. `@supabase/ssr` 0.12.7 is a declared dependency and is imported by nothing — it targets server-rendered auth flows that this SPA does not have.

### Lint — Oxlint 1.94.0

`.oxlintrc.json` enables `react` and `oxc` plugins with two rules: `react/rules-of-hooks: error` and `react/only-export-components: warn`. No formatter (no Prettier config), no type-aware rules, and no CI invocation.

## Database Stack

| Element | Detail |
|---|---|
| Engine | Supabase-managed PostgreSQL (15+), reached over PostgREST |
| Extensions | `uuid-ossp`, `pgcrypto`, `vector` (pgvector) |
| Enumerated types | 7 — `user_role_enum`, `sentiment_enum`, `priority_enum`, `issue_status_enum`, `recommendation_status_enum`, `job_status_enum`, `integration_type_enum` |
| Tables | 11 — `profiles`, `workspaces`, `workspace_members`, `datasets`, `detected_issues`, `feedback_records`, `recommendations`, `website_integrations`, `chatbot_conversations`, `chatbot_messages`, `analysis_jobs` |
| Indexes | 18 B-tree (`idx_<table>_<column>`) + 1 HNSW on `feedback_records.embedding` (`vector_cosine_ops`), created inside an exception-swallowing `DO` block |
| Vector width | 384 — the dimension of `all-MiniLM-L6-v2`, named in a schema comment; no embedding model is shipped or called |
| Functions | `match_feedback_records(...)` (SECURITY DEFINER, cosine k-NN), `is_workspace_member(ws_id)` (SECURITY DEFINER, STABLE), `handle_new_user()` (trigger body) |
| Trigger | `on_auth_user_created` on `auth.users` AFTER INSERT — creates profile, default workspace, owner membership |
| Security | RLS enabled on all 11 tables; 20 policies; identity anchored on `auth.uid()` |
| Identity model | App-generated `TEXT` primary keys; `UUID` for auth-linked columns (`profiles.id`, `workspace_members.user_id`, `created_by`, `resolved_by`) |
| Migration tooling | **None** — one hand-applied 486-line DDL file plus a 23-line grants file |
| Auth | Supabase Auth (email/password), with the signup trigger creating profile + workspace + membership |

## Hosting and Operations Stack

| Concern | Implementation |
|---|---|
| Frontend host | Vercel, static build; `vercel.json` rewrites every path except `assets/`, `favicon*`, `icons*` to `/index.html` |
| Backend host | Render, free web service, root `backend/`, Python 3.11.9, health check on `/health`, sleeps after 15 min idle (~30 s cold start) |
| Containerization | None — no Dockerfile, no compose file |
| Reverse proxy / gateway | Platform-provided on both hosts |
| TLS | Platform-provided |
| Secrets | Host environment variables (`sync: false` in `render.yaml`); `.env` locally, gitignored |
| Observability | `logging.basicConfig` to stdout only. No APM, no structured logs, no metrics, no alerting, no distributed tracing |
| CI/CD | None. Deployment is push-triggered by the hosts; nothing tests, lints, or gates a merge |
| Backup / DR | Delegated to Supabase |

## Version and Reproducibility Notes

1. **Python dependency resolution is non-deterministic.** Every requirement is a lower bound (`>=`), and there is no `requirements.lock`, `poetry.lock`, or `pip-tools` output. A Render rebuild today and one next quarter will resolve different versions; `fastapi`, `pydantic`, and `starlette` all ship breaking changes within major lines occasionally, and `starlette 1.7.0` in the local venv is well ahead of what `>=0.110.0` implies.
2. **Runtime mismatch.** `README.md:15` says Python 3.10+; `render.yaml:12` pins 3.11.9; the committed local virtualenv was built with CPython 3.10.9. All three are live claims.
3. **Node dependency resolution is deterministic** via `package-lock.json` (v3), but `package.json` does not declare an `engines.node`, and `npm ci` is never run by anything automated.
4. **`scikit-learn`, `scipy`, and `numpy`** are installed for one unused import and dominate the deployment size, driving the two-host architecture.
5. **`@supabase/ssr`, `@types/react`, `@types/react-dom`** are declared dependencies with no consumer.
6. **The database schema is unversioned.** Two environments (or two developers) can be on different schemas with no detection; `supabase_schema.sql` is idempotent (`IF NOT EXISTS`, `DO $$ ... EXCEPTION WHEN duplicate_object`) but is not compared, diffed, or tracked.
