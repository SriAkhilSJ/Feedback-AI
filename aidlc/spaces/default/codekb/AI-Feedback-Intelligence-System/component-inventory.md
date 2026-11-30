# Component Inventory

Sixteen components: seven backend capability modules, four backend infrastructure modules, three frontend modules, one platform module, and one deployment module. Each entry names its files, its single responsibility, what it depends on, what depends on it, and the state it holds.

## Dependency Graph

```mermaid
flowchart TD
    SPA["Frontend Single-Page Application"] --> Client["Frontend API Client"]
    SPA --> Ctx["Frontend Auth & Workspace Context"]
    Client --> API["Backend API Application"]
    API --> AuthWS["Authentication & Workspace Module"]
    API --> Ingest["Dataset Ingestion Pipeline"]
    API --> NLP["NLP Analysis Services"]
    API --> Issues["Issue Detection & Resolution Module"]
    API --> Recs["Recommendation Engine"]
    API --> Trends["Historical Trend Analyzer"]
    API --> Chat["Chatbot Assistant Service"]
    API --> Integ["Web Integration Module"]
    API --> Reports["Report Generation Module"]
    Ingest --> NLP
    Ingest --> Issues
    Ingest --> Recs
    Issues --> NLP
    Recs --> Issues
    Trends --> Store["In-Memory Data Store"]
    Chat --> Trends
    Chat --> Store
    Reports --> Store
    Issues --> Store
    Recs --> Store
    Ingest --> Store
    API --> Persist["Supabase Persistence Layer"]
    AuthWS --> Persist
    Persist --> Cloud[("Supabase PostgreSQL + Auth")]
    Deploy["Deployment & Runtime Configuration"] -.->|"configures"| SPA
    Deploy -.->|"configures"| API
```

Text fallback: the SPA drives everything through the API client and the auth/workspace context. The API application fans out to nine capability modules and to the persistence layer. The ingestion pipeline composes the NLP services, issue detection, and the recommendation engine. Issue detection also uses the NLP services (priority scoring), and the recommendation engine consumes issue records. The trend analyzer, reports, and the chatbot read the in-memory store directly, and the chatbot additionally calls the trend analyzer. The deployment module configures both deployables rather than being imported by either.

---

## Backend API Application

- **Files** — `backend/app/main.py`, `backend/app/config.py`, `backend/app/__init__.py`
- **Responsibility** — Compose the HTTP surface: build the `FastAPI` instance with title/version/OpenAPI paths, register `CORSMiddleware`, mount eleven routers under `/api`, expose the health and root probes, and own the environment contract (`Settings`).
- **Dependencies** — All eleven routers; `database.is_supabase_connected`; `pydantic-settings`, `python-dotenv`, `fastapi`.
- **Depended on by** — The ASGI server (`uvicorn app.main:app`), `render.yaml`'s `startCommand`, and every other backend component (each imports `app.config.settings`).
- **Key interfaces** — `app` (the ASGI callable); `settings` (module-level `Settings` singleton); `GET /health`, `GET /api/health`, `GET /`.
- **Notable behaviour** — `ALLOWED_ORIGINS` is typed `str` on purpose; a `List[str]` field makes pydantic-settings attempt JSON decoding of the comma-separated value and raise at import (`config.py:16-18`). CORS is `["*"]` only when `ENVIRONMENT == "development"`. `logging.basicConfig` at INFO is the only observability configuration.
- **State** — None beyond the settings singleton.

## Authentication & Workspace Module

- **Files** — `backend/app/routes/auth.py`, `backend/app/routes/workspaces.py`, `backend/app/schemas/auth.py`
- **Responsibility** — Proxy Supabase Auth for register/login, report an identity on `/me`, and list/create workspaces.
- **Dependencies** — `app.database.get_db`, `is_supabase_connected`; `UserRegister` / `UserLogin` / `WorkspaceCreate` / `WorkspaceResponse` / `UserRole`.
- **Depended on by** — The SPA's login and registration pages call supabase-js directly, not this module; the module's only real consumer is the health probe indirectly (settings) and nothing else.
- **Key interfaces** — `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `GET /api/workspaces`, `POST /api/workspaces`.
- **Notable behaviour** — `GET /api/auth/me` returns a hard-coded `analyst@lunetron.com` profile for every caller. `GET /api/workspaces` selects every row with no membership filter and degrades to a two-item mock list. `POST /api/workspaces` references the undefined name `WorkspaceRole` and raises `NameError` on every call. No route in this or any other module validates a bearer token, so this module is the *only* place authentication logic exists and it does not protect anything.
- **State** — `MOCK_WORKSPACES` module constant (read-only).

## Dataset Ingestion Pipeline

- **Files** — `backend/app/routes/upload.py`, `backend/app/routes/feedback.py`, `backend/app/services/file_processor.py`, `backend/app/services/preprocessing.py`, `backend/app/schemas/datasets.py`, `backend/app/schemas/feedback.py`, `backend/sample_data/generate_samples.py`, `backend/sample_data/September_Feedback.csv`, `backend/sample_data/October_Feedback.xlsx`, `backend/sample_data/November_Feedback.csv`
- **Responsibility** — Turn bytes into analysed records: read CSV/Excel, auto-detect semantic columns, validate and deduplicate each row, drive the per-record analysis chain, then orchestrate clustering and recommendation in one pass; expose batch upload, dataset listing, sample loading, sample clearing, single-record intake, and record browsing.
- **Dependencies** — `NLP Analysis Services` (clean/validate/sentiment/category/topics/priority), `Issue Detection & Resolution Module` (clustering), `Recommendation Engine` (expansion), `In-Memory Data Store` (all writes), `Supabase Persistence Layer` (best-effort), `pandas`, `openpyxl`.
- **Depended on by** — The SPA's upload, dataset history, and direct-collection pages; the in-memory store's import-time seeding calls `FileProcessor.process_dataset`.
- **Key interfaces** — `FileProcessor.process_dataset(file_bytes, filename, workspace_id, time_period, custom_mapping) -> {dataset, records, issues, recommendations, summary}`; `FileProcessor.detect_columns(df) -> mapping`; `FileProcessor.read_dataframe(bytes, filename) -> DataFrame`; `TextPreprocessor.clean_text` / `is_valid_feedback` / `detect_duplicates`; `POST /api/upload/files`, `GET /api/upload/datasets`, `POST /api/upload/load-samples`, `DELETE /api/upload/clear-samples`, `POST /api/feedback`, `GET /api/feedback`.
- **Notable behaviour** — Column detection matches header keywords by unanchored regex, so `date` matches `submission_date` and an `id` pattern can capture an unrelated column; the feedback fallback is "the object column with the longest mean string length". A parse failure on one row increments `failed_records` and continues. The batch is rejected only when no feedback column resolves. `POST /api/feedback` builds ids from `int(now.timestamp())`, so two submissions in the same second collide. `GET /api/feedback` filters the entire store without applying `workspace_id`. Sample loading runs twice at startup (once here on demand, once in `data_store` at import) and the two implementations resolve file paths in different orders.
- **State** — No own state; all persistence is delegated to the two stores.

## NLP Analysis Services

- **Files** — `backend/app/services/sentiment.py`, `backend/app/services/categorization.py`, `backend/app/services/topic_extraction.py`, `backend/app/services/priority_engine.py`
- **Responsibility** — The four per-record analysers: sentiment polarity with rating calibration, ten-domain category classification, key-phrase extraction, and the transparent multi-factor priority score.
- **Dependencies** — `nltk` (VADER), `scikit-learn` (imported, unused), `re`.
- **Depended on by** — `Dataset Ingestion Pipeline`, `Web Integration Module`, `Issue Detection & Resolution Module` (priority re-scoring).
- **Key interfaces** — `SentimentAnalyzer.analyze(text, rating=None) -> {sentiment, score, confidence}`; `CategoryClassifier.classify(text, override_category=None) -> str`; `TopicExtractor.extract_topics(text, max_topics=3) -> List[str]`; `PriorityEngine.calculate_priority(text, sentiment, sentiment_score, frequency_count=1) -> (priority, score, reasoning)`.
- **Notable behaviour** — All four are stateless `@staticmethod` namespaces over module-level knowledge tables. At import, `sentiment.py` attempts `nltk.download('vader_lexicon', quiet=True)` and falls back to a 9-word positive / 10-word negative keyword heuristic on failure. Sentiment banding is fixed at ±0.05. Category scoring counts word-boundary keyword hits and takes the argmax with no tie-break beyond dict order. Topic extraction checks nine canonical regexes then fills remaining slots with the first distinct words of length ≥ 3 that are not in an 11-word stop list — `TfidfVectorizer` is imported at line 3 and never used. Priority sums three weighted components and caps at 10.0, always producing a prose justification.
- **State** — Module-level constants only; `vader_analyzer` is a read-only singleton.

## Issue Detection & Resolution Module

- **Files** — `backend/app/routes/issues.py`, `backend/app/services/issue_detection.py`, `backend/app/schemas/issues.py`
- **Responsibility** — Group negatives into trackable issues with a stable identity and severity, and let operators move them Pending → In Progress → Resolved while recording the action taken.
- **Dependencies** — `NLP Analysis Services` (`PriorityEngine`), `In-Memory Data Store` (`ISSUES_STORE`), `Supabase Persistence Layer` (read only), `hashlib`, `collections.defaultdict`.
- **Depended on by** — `Dataset Ingestion Pipeline` (clustering during a batch), `Recommendation Engine` (consumes issue records), the SPA's dashboard and issue pages.
- **Key interfaces** — `IssueDetector.cluster_issues(records, workspace_id) -> List[dict]`; `GET /api/issues`, `PATCH /api/issues/{issue_id}`.
- **Notable behaviour** — Candidate set is negatives plus anything already at Critical/High/Medium. Grouping key is `"<category>::<primary_topic>"`, where the primary topic is the first extracted topic. Identity is `iss-<md5(workspace:title)[:8]>`, deliberately stable across restarts (`hash()` is salted, `md5` is not) and scoped per tenant — the inline comment at lines 63-66 records this reasoning. Only five titles are specific; everything else gets `"Recurring <topic> Issue in <category>"`, so distinct complaints can collapse into one issue. `severity` is the mean stored priority score, raised by 1.5 for groups of ≥ 10; `priority` is independently recomputed from a fixed `-0.7` sentiment and the *first* record's text, so the two can disagree. The response model omits `supporting_feedback_ids`, breaking traceability from an issue back to its records at the API boundary. `PATCH` mutates the in-memory list only.
- **State** — Reads/writes `ISSUES_STORE`; owns no state.

## Recommendation Engine

- **Files** — `backend/app/services/recommendation_engine.py`, `backend/app/routes/recommendations.py`, `backend/app/schemas/recommendations.py`
- **Responsibility** — Produce one evidence-grounded action per issue from a category playbook, and let operators accept, reject, progress, complete, or annotate it.
- **Dependencies** — Issue records (as plain dicts), `In-Memory Data Store` (`RECOMMENDATIONS_STORE`), `datetime`.
- **Depended on by** — `Dataset Ingestion Pipeline` (called at the end of every batch), `Report Generation Module` (embeds the top four), the SPA's recommendation page.
- **Key interfaces** — `RecommendationEngine.generate_recommendations(issues, workspace_id) -> List[dict]`; `GET /api/recommendations`, `PATCH /api/recommendations/{rec_id}`.
- **Notable behaviour** — `ACTION_PLAYBOOK` covers six categories (Infrastructure, Food and Canteen, Teaching, Customer Service, Product Quality, Technical Issues); the classifier emits ten, so Transportation, Pricing, Events, and Management silently receive the generic "conduct departmental review" default. Recommendation ids derive from issue ids by stripping the first four characters (`rec-` + the issue hash), so identity is stable. The evidence sentence is a template over the complaint count and category. The list endpoint is not workspace-filtered. Updates are in-memory only.
- **State** — Reads/writes `RECOMMENDATIONS_STORE`.

## Historical Trend Analyzer

- **Files** — `backend/app/services/historical_analysis.py`, `backend/app/routes/trends.py`
- **Responsibility** — Compute cohort-over-cohort deltas — positive and negative rates, complaint reduction, per-category movement — and classify the trajectory.
- **Dependencies** — Record and dataset dicts, `collections.Counter`, `In-Memory Data Store` (`/compare` reads it exclusively), `Supabase Persistence Layer` (`/monthly` prefers it).
- **Depended on by** — `Chatbot Assistant Service` (cohort comparison intent), the SPA's dashboard (monthly series) and trend page (comparison).
- **Key interfaces** — `HistoricalAnalyzer.compare_cohorts(records_a, records_b, name_a, name_b) -> {cohort_a, cohort_b, deltas}`; `GET /api/trends/monthly`, `GET /api/trends/compare`.
- **Notable behaviour** — Two hard-coded thresholds drive the verdict: improving requires positive shift > 5.0 pp **and** complaint drop > 10%; declining requires shift < −5.0 pp; otherwise stable. `total = len(records) or 1` means an empty cohort reports one record and 0.0% instead of "no data". Monthly grouping uses `%b`, collapsing the same month across years. Cohort selection in `/compare` is substring matching on dataset id and submission date, with a hidden fallback to `"09"`/`"11"` or `"sep"`/`"nov"` when the requested cohort is empty.
- **State** — None.

## Chatbot Assistant Service

- **Files** — `backend/app/services/chatbot_service.py`, `backend/app/routes/chatbot.py`, `backend/app/schemas/chatbot.py`
- **Responsibility** — Answer natural-language questions about a workspace by routing the message to one of five deterministic handlers, computing from live records, and returning markdown with cited source snippets.
- **Dependencies** — `Historical Trend Analyzer` (comparison intent), `routes/analysis.fetch_records_and_meta` (the only route-to-route import in the backend), record/issue/dataset dicts.
- **Depended on by** — The SPA's chat page. Nothing else.
- **Key interfaces** — `ChatbotService.answer_query(query, workspace_id, records, issues, datasets) -> {reply, sources_cited}`; `POST /api/chatbot/query`, `GET /api/chatbot/conversations`.
- **Notable behaviour** — Intent selection is first-match-wins over lowercase substring tests in file order: compare → complaints → status → category → default. Because matching is `w in message`, short tokens over-match (`"vs"` fires on "obvious"). The comparison branch appends a fixed sentence asserting Wi-Fi complaints were mitigated by IT upgrades — true of the demo narrative, not derived from data. Citations are the first three matching records or issues; `similarity` is the literal `0.92` set by the route. No embedding, no vector search, no LLM call, and no conversation persistence although the schema defines `chatbot_conversations` and `chatbot_messages`. `GET /conversations` returns a one-element module constant.
- **State** — `CONVERSATIONS` module constant (read-only).

## Web Integration Module

- **Files** — `backend/app/routes/integrations.py`, `backend/app/schemas/integrations.py`
- **Responsibility** — Manage external ingestion channels: list and create integrations, scrape a public URL, and accept inbound webhook feedback.
- **Dependencies** — `NLP Analysis Services` (all four), `In-Memory Data Store` (`RECORDS_STORE`), `httpx`, `beautifulsoup4`, `re`.
- **Depended on by** — Third-party callers only. No SPA page calls it (`Integrations.jsx` imports no API module).
- **Key interfaces** — `GET /api/integrations`, `POST /api/integrations`, `POST /api/integrations/crawl?workspace_id=&url=`, `POST /api/integrations/webhook/{api_key}`.
- **Notable behaviour** — The `workspace_id` filter is defeated by `or workspace_id.startswith("ws-")`, which is true for every real id. New API keys are minted with Python's salted `hash()`, so a key changes on every process restart. The crawl path performs a real outbound GET with a 10-second timeout and no robots.txt check regardless of the docstring and UI copy; a non-200 upstream is re-raised as `HTTPException(400)` and then caught by the outer handler and re-emitted as `500`. The webhook handler accepts any `api_key` — the path parameter is never compared to anything — and hard-codes `workspace_id: "ws-enterprise-01"`. Seed data contains a committed key literal. Neither path writes to Supabase, and neither ever creates an `analysis_jobs` row.
- **State** — `INTEGRATIONS_STORE` module-level list (mutated by `POST`); appends to `RECORDS_STORE`.

## Report Generation Module

- **Files** — `backend/app/services/report_generator.py`, `backend/app/routes/reports.py`, `backend/app/schemas/reports.py`
- **Responsibility** — Compose a PDF executive report and a CSV record export, and serve them as downloads.
- **Dependencies** — `reportlab` (`SimpleDocTemplate`, `Table`, `ParagraphStyle`), `csv`, `io`, `In-Memory Data Store` (all three collections).
- **Depended on by** — The SPA's reports page (via a hand-built URL, not the API client).
- **Key interfaces** — `ReportGenerator.generate_pdf_report(workspace_name, records, issues, recommendations, report_type) -> bytes`; `ReportGenerator.generate_csv_report(records) -> str`; `POST /api/reports/generate`, `GET /api/reports/download/{report_id}`.
- **Notable behaviour** — The PDF is a letter-size document with 36 pt margins, four custom styles, a three-column KPI table (7 rows), a five-column issue table (header + up to 8 rows), and up to four recommendation blocks. Text is not escaped before being placed in ReportLab paragraph markup, so `<`, `>` or `&` in a generated title can corrupt the document. The CSV writes nine fixed columns with topics joined by `"; "`. `/generate` builds no report and persists nothing — it returns a URL shape only. `/download` accepts any `report_id`, ignores `workspace_id`, and always returns `200`, reading whichever records happen to be in memory.
- **State** — None.

## In-Memory Data Store

- **Files** — `backend/app/services/data_store.py`
- **Responsibility** — Hold the process-local copy of datasets, feedback records, issues, and recommendations, and seed the three demonstration cohorts at import time so the product is usable with no cloud configuration.
- **Dependencies** — `FileProcessor` (called during seeding), `os`, the bundled `sample_data` files.
- **Depended on by** — Nine of eleven route modules; `Dataset Ingestion Pipeline`, `Issue Detection & Resolution Module`, `Recommendation Engine`, `Historical Trend Analyzer`, `Chatbot Assistant Service`, `Report Generation Module`.
- **Key interfaces** — `DATASETS_STORE: Dict[str, dict]`, `RECORDS_STORE: List[dict]`, `ISSUES_STORE: List[dict]`, `RECOMMENDATIONS_STORE: List[dict]`, `init_default_samples_if_empty(workspace_id="ws-enterprise-01")`.
- **Notable behaviour** — Seeding runs at module import (line 48), so merely importing the package parses three files with pandas and populates ~142 records. Failure to find `sample_data` is swallowed and reported through `print()` rather than the logger. `DATASETS_STORE` is keyed; the other three are append-only lists with no uniqueness enforcement, so calling `POST /api/upload/load-samples` repeatedly duplicates records. There is no locking, no TTL, no workspace partitioning, and no reset hook. Because four endpoints read these lists *instead of* the database, the store is not a cache — it is a second source of truth, and it is empty again after every restart until re-seeded.
- **State** — The four collections (mutable, module-level, unbounded, process-wide).

## Supabase Persistence Layer

- **Files** — `backend/app/database.py`, `backend/database/supabase_schema.sql`, `backend/database/grant_permissions.sql`, `backend/.env.example`
- **Responsibility** — Construct and expose the PostgREST client used for all cloud reads and writes, and define the PostgreSQL schema the application expects: 11 tables, 7 enum types, 18 indexes, one vector index, one similarity RPC, RLS policies, and a signup trigger.
- **Dependencies** — `supabase` Python client, `pgvector`, `pgcrypto`, `uuid-ossp`, `auth.users`.
- **Depended on by** — `Backend API Application`, `Authentication & Workspace Module`, `Dataset Ingestion Pipeline`, `Issue Detection & Resolution Module` (read), `Historical Trend Analyzer` (read).
- **Key interfaces** — `get_db() -> Client | None`, `is_supabase_connected() -> bool`; tables `profiles`, `workspaces`, `workspace_members`, `datasets`, `feedback_records`, `detected_issues`, `recommendations`, `website_integrations`, `chatbot_conversations`, `chatbot_messages`, `analysis_jobs`; function `match_feedback_records`; helper `is_workspace_member`; trigger `on_auth_user_created`.
- **Notable behaviour** — The schema is applied by hand through the Supabase SQL editor; there is no migration chain, no seed script, and no versioning, so a redeploy to a new project means re-running one 486-line file. `database.py` prefers `SUPABASE_SERVICE_ROLE_KEY`, which is documented as bypassing RLS (`README.md:117`) — correct for server-side aggregation, and the reason the API's own queries are not constrained by the policies. `is_supabase_connected()` reports client construction, not connectivity, so a wrong key still yields `database_connected: true`. App-generated primary keys are `TEXT` (so the in-memory engine and Postgres share identifiers) while auth-linked columns are `UUID`. Two schema elements have no writer: `feedback_records.embedding` and therefore `match_feedback_records`; and `chatbot_conversations` / `chatbot_messages` / `analysis_jobs` have no writer at all.
- **State** — `supabase_client` module-level singleton, set once at import and never refreshed.

## Frontend Single-Page Application

- **Files** — `frontend/src/main.jsx`, `frontend/src/App.jsx`, `frontend/src/components/*` (Canvas3D, Navbar, Sidebar), `frontend/src/layouts/DashboardLayout.jsx`, `frontend/src/pages/*` (15), `frontend/src/index.css`, `frontend/src/App.css`, `frontend/src/assets/*`, `frontend/public/*`, `frontend/index.html`
- **Responsibility** — Render the product: a public marketing landing page, login and registration, and a twelve-section authenticated dashboard covering collection, upload, integrations, analysis, issues, trends, recommendations, chat, reports, dataset history, and settings.
- **Dependencies** — `Frontend API Client`, `Frontend Auth & Workspace Context`, `react` 19, `react-router-dom` 7, `tailwindcss` 3, `recharts`, `framer-motion`, `lucide-react`, `three` + `@react-three/fiber` + `@react-three/drei`.
- **Depended on by** — Vercel static hosting.
- **Key interfaces** — 18 routes: `/`, `/login`, `/register`, `/dashboard` (index + `collect`, `upload`, `integrations`, `analysis`, `issues`, `trends`, `recommendations`, `chatbot`, `reports`, `datasets`, `settings`), and `*` → `/`. `ProtectedRoute` gates on `useAuth()`.
- **Notable behaviour** — Route protection is client-side only; anything reachable by URL is reachable without a session if the guard's `user` state resolves. `Integrations.jsx` is presentation-only — its primary button has no handler. `Reports.jsx` constructs its download URL from a hard-coded `http://localhost:8000`. `TrendAnalysis.jsx` embeds a plausible four-category Sep/Nov fallback series so a failed fetch still renders a chart. `Dashboard.jsx` is the only heavy page (21.7 KB) and issues four parallel requests. Template residue remains: `App.css` Vite rules, `react.svg`, `vite.svg`, `<title>frontend</title>`, `package.json` name `"frontend"` and version `"0.0.0"`.
- **State** — Per-page `useState` for data, filters, and loading; no global store beyond the two contexts.

## Frontend Auth & Workspace Context

- **Files** — `frontend/src/context/AuthContext.jsx`, `frontend/src/context/WorkspaceContext.jsx`
- **Responsibility** — Hold the session and the tenant selection for the whole app, and expose the operations pages call (`login`, `register`, `logout`, `selectWorkspace`, `createWorkspace`, `addMember`, `updateMemberRole`, `removeMember`).
- **Dependencies** — `services/supabaseClient.js`, `services/api.js` (`workspaceApi`, imported but never invoked), `localStorage`.
- **Depended on by** — Every page and both layout components.
- **Key interfaces** — `useAuth() -> {user, session, loading, login, register, logout, isSupabaseConfigured}`; `useWorkspace() -> {workspaces, currentWorkspace, selectWorkspace, createWorkspace, members, addMember, updateMemberRole, removeMember, loading}`.
- **Notable behaviour** — Auth is Supabase-native when configured; otherwise a `demo_user` record is written to `localStorage` and any credentials are accepted (`AuthContext.jsx:61-70`), which is why the product is explorable without keys. The access token is mirrored to `localStorage.supabase_auth_token` and attached by the API client, but nothing server-side validates it. The workspace list is **three hard-coded seeds** (`ws-enterprise-01`, `ws-campus-02`, `ws-saas-03`) and the member list is four hard-coded seeds; no fetch ever replaces them. Only the selection persists (`active_workspace_id`), and one best-effort `supabase.from('workspaces').insert` is attempted on create with the error caught and warned, not surfaced.
- **State** — `user`, `session`, `loading`, `workspaces`, `currentWorkspace`, `members`; persisted keys `demo_user`, `supabase_auth_token`, `active_workspace_id`.

## Frontend API Client

- **Files** — `frontend/src/services/api.js`, `frontend/src/services/supabaseClient.js`
- **Responsibility** — One Axios instance with a base URL and bearer-token interceptor, plus eleven grouped verb wrappers; and a Supabase client that degrades to a stub when unconfigured.
- **Dependencies** — `axios`, `@supabase/supabase-js`, `import.meta.env`.
- **Depended on by** — `Frontend Single-Page Application`, `Frontend Auth & Workspace Context`.
- **Key interfaces** — `api` (default export); `authApi`, `workspaceApi`, `uploadApi`, `feedbackApi`, `analysisApi`, `trendsApi`, `issuesApi`, `recommendationsApi`, `chatbotApi`, `integrationsApi`, `reportsApi`; `supabase`, `isSupabaseConfigured`.
- **Notable behaviour** — `baseURL` is `VITE_API_BASE_URL` or `http://localhost:8000/api`. The interceptor reads `supabase_auth_token` then `auth_token` and sets `Authorization: Bearer`, which the backend ignores. `isSupabaseConfigured` is false when the URL or key is empty **or still contains a placeholder** (`your-project`, `your-supabase`), which is what lets a copied `.env.example` fall through to demo mode. The stub implements only the methods the app touches (`getSession`, `onAuthStateChange`, `signInWithPassword`, `signUp`, `signOut`, `resetPasswordForEmail`, `from().select().eq().single()`). `mapColumns` targets `/upload/column-mapping`, which no backend route implements; six other wrappers are defined and never called.
- **State** — None beyond the Axios instance.

## Deployment & Runtime Configuration

- **Files** — `render.yaml`, `frontend/vercel.json`, `frontend/.env.example`, `backend/.env.example`, `DEPLOY.md`, `README.md`, `start_all.ps1`, `start_backend.ps1`, `start_backend.bat`, `start_frontend.ps1`, `start_frontend.bat`, `.gitignore`, `Blueprint.html`
- **Responsibility** — Describe both deployments, the environment contract each side needs, and the two-terminal local workflow; keep secrets and build artefacts out of version control.
- **Dependencies** — Render Blueprint schema, Vercel rewrite config, PowerShell/cmd, git ignore rules.
- **Depended on by** — Nothing at runtime; it is consumed by the platforms and by operators.
- **Key interfaces** — `render.yaml`: one `web` service, `runtime: python`, `plan: free`, `rootDir: backend`, build `pip install --upgrade pip && pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, `healthCheckPath: /health`, `PYTHON_VERSION 3.11.9`, `ENVIRONMENT production`, and five `sync: false` secrets. `vercel.json`: rewrite all non-asset paths to `/index.html`. Env contract: backend `PORT`, `ENVIRONMENT`, `ALLOWED_ORIGINS`, `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `LLM_PROVIDER`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `STORAGE_BUCKET`, `MAX_UPLOAD_SIZE_MB`; frontend `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_BASE_URL`.
- **Notable behaviour** — `DEPLOY.md` documents the reason for the two-host split (317 MB of Python dependencies against Vercel's 250 MB limit) and the exact env matrix per host; `VITE_API_BASE_URL` must point at `<render-host>/api` or the SPA silently falls back to localhost. The `.gitignore` excludes `.env` while whitelisting `.env.example`. `SUPABASE_JWT_SECRET` is declared in settings and never read by logic. `MAX_UPLOAD_SIZE_MB` and `STORAGE_BUCKET` are declared and never enforced. Free Render instances sleep after 15 minutes (~30 s cold start), which interacts badly with the SPA's 10-second scrape timeout and with any non-retried request.
- **State** — None at runtime.

## Component Interaction Summary

| Component | Owns state | Writes to persistence | Reads from persistence |
|---|---|---|---|
| Backend API Application | no | no | no |
| Authentication & Workspace Module | no | no (Supabase Auth handles it) | yes |
| Dataset Ingestion Pipeline | no | in-memory + best-effort cloud | yes |
| NLP Analysis Services | no | no | no |
| Issue Detection & Resolution Module | no | in-memory only | yes (list only) |
| Recommendation Engine | no | in-memory only | no |
| Historical Trend Analyzer | no | no | yes (`/monthly` only) |
| Chatbot Assistant Service | no | no | indirectly |
| Web Integration Module | `INTEGRATIONS_STORE` | in-memory only | no |
| Report Generation Module | no | no | in-memory only |
| In-Memory Data Store | **yes (4 collections)** | n/a | n/a |
| Supabase Persistence Layer | client singleton | yes | yes |
| Frontend Single-Page Application | per-page state | no | no |
| Frontend Auth & Workspace Context | **yes (session + tenant)** | localStorage | no |
| Frontend API Client | no | no | no |
| Deployment & Runtime Configuration | n/a | n/a | n/a |

The three components that hold real state — `In-Memory Data Store`, `Frontend Auth & Workspace Context`, and the client singleton inside `Supabase Persistence Layer` — are exactly the three that are created once at import and never reset. Every consistency problem documented in the Code Quality Assessment traces back to that fact.
