# API Documentation

## Overview

| Property | Value |
|---|---|
| Style | REST over HTTP/1.1, JSON bodies (plus multipart and binary responses) |
| Framework | FastAPI 0.110+, served by Uvicorn |
| Base path | `/api` for all business endpoints; two health probes also exist at the root |
| Routers | 11, mounted in `backend/app/main.py:45-55` |
| Handlers | 31 HTTP handlers (32 route decorators, since `/health` is registered on two paths) |
| Interactive docs | `/docs` (Swagger UI) and `/redoc`, both enabled unconditionally |
| Versioning | None. No `/v1` segment, no version header, no deprecation policy. `settings.VERSION = "1.0.0"` appears only in `/health` and `/` payloads |
| Authentication | **None enforced.** No route declares a dependency; no code verifies the `Authorization` header the SPA sends |
| Authorisation | Implicit: every tenant-scoped handler accepts a caller-supplied `workspace_id` and trusts it |
| Rate limiting | None |
| Request IDs / tracing | None |
| Error format | FastAPI default `{"detail": ...}` — `detail` is a string for `HTTPException` and a list of field objects for validation failures. There is no application error envelope, no error code, and no request id |
| Idempotency | Not implemented. `PATCH` handlers are naturally idempotent by effect; `POST` handlers are not |
| Pagination | `GET /api/feedback` only, offset/limit. No other list endpoint paginates |

## Authentication and Security Posture

Three facts govern the whole surface:

1. **No handler authenticates.** `backend/app/routes/auth.py` implements register/login against Supabase Auth so the SPA can obtain a session, but the API itself never inspects it. `GET /api/auth/me` returns a fixed literal.
2. **The backend uses the service-role key** when `SUPABASE_SERVICE_ROLE_KEY` is set (`database.py:13`), which bypasses the Row Level Security policies declared in `supabase_schema.sql:326-446`. RLS therefore protects any direct browser→Supabase access (auth, session) but not the API's own queries.
3. **CORS is the only gate.** In `ENVIRONMENT=development` it is `allow_origins=["*"]` with `allow_credentials=True` (`main.py:37`); in production it is the comma-separated `ALLOWED_ORIGINS`. That is an origin policy, not an authentication policy.

## Common Conventions

- **Workspace scoping** — `workspace_id` is a required query parameter on every read of tenant data and a required form field on upload. It is a free string; unknown values do not error and frequently fall back to whole-store data.
- **Enums** — `sentiment` ∈ `positive|negative|neutral`; `priority` ∈ `critical|high|medium|low`; issue `status` ∈ `pending|in_progress|resolved`; recommendation `status` ∈ `pending|accepted|rejected|in_progress|completed`; job `status` ∈ `queued|processing|completed|failed`; integration `integration_type` ∈ `url|api_webhook|embedded_form`; member `role` ∈ `owner|admin|analyst|viewer`. All are `str` enums, so they serialise as their lowercase string and are case-sensitive on input (a lowercase-only match).
- **Timestamps** — ISO-8601 strings. Naive `datetime.utcnow()` is used widely (`feedback.py:25`, `integrations.py:77`, `issues.py:73`, `recommendations.py:39`, `reports.py:13`), and `datetime.fromisoformat(...)` is used to rehydrate, which is why several responses carry no timezone offset.
- **Ids** — app-generated primary keys are `TEXT` with readable prefixes (`ws-`, `ds-`, `fb-`, `iss-`, `rec-`, `int-`, `conv-`, `rep-`); auth-linked keys are `UUID`.

---

## Endpoint Reference

### Health and Root

#### `GET /health` and `GET /api/health`
Liveness plus database-connectivity report. Registered twice on the same function (`main.py:58-59`).
- Parameters: none.
- Response `200`:
  ```json
  {
    "status": "healthy",
    "app_name": "AI Feedback Intelligence System",
    "version": "1.0.0",
    "environment": "production",
    "database_connected": true
  }
  ```
- `database_connected` is `is_supabase_connected()` — whether the client object was constructed at import, not whether the database answers. A wrong key yields `true` here.
- Used by `render.yaml:9` as `healthCheckPath`.

#### `GET /`
Identity and discovery payload.
- Response `200`: `{"system", "organization": "Lunetron Web Services", "version", "documentation": "/docs"}`.

### Authentication — `/api/auth`

Authentication is delegated to Supabase Auth; the API is a thin proxy with a mock fallback. **No token issued by these endpoints is ever validated by this API.**

#### `POST /api/auth/register`
- Body (`UserRegister`): `email` (EmailStr), `password` (min 6), `full_name` (required), `company_name` (optional, default `"My Organization"`).
- Behaviour: when Supabase is connected, calls `db.auth.sign_up` forwarding `full_name` and `company_name` as user metadata, and returns `{"status": "success", "user": ..., "session": ...}`. A trigger on `auth.users` (`supabase_schema.sql:483-486`) creates the profile, a default workspace named from `company_name`, and an owner membership.
- Errors: Supabase exceptions are re-raised as `400` with `str(e)` as `detail`.
- Offline: returns a synthetic `{"status": "success", "message": "User registered (offline dev mode)", "user": {"id": "mock-user-123", ...}}`.

#### `POST /api/auth/login`
- Body (`UserLogin`): `email`, `password`.
- Behaviour: `sign_in_with_password`, returning `{"status", "user", "session"}`.
- Errors: `401` with the literal detail `"Invalid credentials or authentication error"` — the underlying message is discarded.
- Offline: `200` with `mock-user-123` and `"token": "dev-jwt-token-sample"`.

#### `GET /api/auth/me`
- No parameters, no auth check.
- Response `200`: always `{"id": "mock-user-123", "email": "analyst@lunetron.com", "full_name": "Lunetron Analyst", "role": "owner"}`. Hard-coded (`auth.py:62-70`).
- Consequence: any caller in any tenant receives the same identity.

### Workspaces — `/api/workspaces`

#### `GET /api/workspaces`
- Response `200`: `List[WorkspaceResponse]` — `id`, `name`, `slug`, `description`, `role`, `created_at`.
- Behaviour: `SELECT * FROM workspaces` with **no filter** (not even by membership), returning every tenant's row when connected and non-empty. Falls back to a two-item `MOCK_WORKSPACES` literal (`ws-default-101` owner, `ws-edu-202` admin).
- Not called by the SPA — `WorkspaceContext` uses hard-coded seeds instead.

#### `POST /api/workspaces`
- Body (`WorkspaceCreate`): `name` (min 2), `description`.
- **Broken.** Line 47 constructs `WorkspaceRole.OWNER`, a name that is never imported (only `UserRole` is, line 3). Every call raises `NameError` → `500 Internal Server Error`.
- Also has no persistence: it builds a dict and returns it without writing anywhere.

### Upload and Datasets — `/api/upload`

#### `POST /api/upload/files`
The primary ingestion entry point. Multipart.
- Form fields: `workspace_id` (required), `time_period` (optional, e.g. `"November 2024"`), `files` (required, `List[UploadFile]`, one or more).
- Accepted types: `.csv` (UTF-8 with Latin-1 fallback), `.xlsx` (openpyxl), `.xls`. Any other extension raises `ValueError` inside the processor and is reported as a per-file failure.
- Behaviour: each file is processed independently through `FileProcessor.process_dataset`. Successes extend the in-memory store and, if connected, write to `datasets`, `feedback_records` (50-row chunks), `detected_issues` (upsert on `id`, `ignore_duplicates=True`), and `recommendations` (same).
- Response `200`: an array, one element per file, each either
  ```json
  {"status": "success", "dataset": { "id", "name", "file_name", "file_type",
     "total_records", "processed_records", "failed_records", "duplicate_records",
     "time_period", "detected_columns", "duration_ms", "created_at" },
   "summary": {"positive_count","negative_count","neutral_count","critical_issues"}}
  ```
  or `{"status": "failed", "filename": ..., "error": ...}`.
- Status codes: always `200`, even when every file failed — failure is expressed inside the body.
- A cloud-write failure is logged at `warning` and does not change the response (`upload.py:134-135`).

#### `GET /api/upload/datasets`
- Query: `workspace_id` (required).
- Response `200`: `List[DatasetResponse]`.
- Behaviour: prefers `SELECT * FROM datasets WHERE workspace_id = ?`; if the result is empty, returns every dataset in the in-memory store **without filtering by workspace** (`upload.py:164-182`) — the local branch constructs a response for every entry in `DATASETS_STORE`.

#### `POST /api/upload/load-samples`
- Form: `workspace_id` (required).
- Behaviour: loads `sample_data/{September_Feedback.csv, October_Feedback.xlsx, November_Feedback.csv}` with periods `"September 2024"`, `"October 2024"`, `"November 2024"`; resolves paths relative to the working directory first, then `backend/sample_data`. Writes in-memory only — **no Supabase write**.
- Response `200`: `{"status", "message": "Loaded 3 demonstration datasets: ...", "datasets_loaded": [names]}`.
- Side effect: repeated calls re-ingest and duplicate records into `RECORDS_STORE` (no dedupe against existing store contents), while dataset rows overwrite by key only where the timestamp-derived id collides.

#### `DELETE /api/upload/clear-samples`
- Query: `workspace_id` (required).
- Behaviour: clears **all four** in-memory collections with `.clear()` — every workspace's data, not the named one. No Supabase deletion.
- Response `200`: `{"status": "success", "message": "Demonstration datasets cleared"}`.
- Not called by the SPA.

### Feedback — `/api/feedback`

#### `POST /api/feedback`
Direct single-record intake with synchronous analysis.
- Body (`FeedbackSubmission`): `text` (required, min 3), `workspace_id` (required), `title`, `category` (default `"Other"`), `rating` (1–5), `department`, `product`, `is_anonymous` (default false), `customer_identifier`, `dataset_id`, `source_type` (default `"direct"`).
- Behaviour: clean → validate → sentiment (rating-calibrated) → category (a valid `category` acts as an override) → topics → priority; append to the in-memory store; best-effort Supabase insert.
- Response `200`: `FeedbackRecordResponse` — `id` (`fb-direct-<unix seconds>`), `workspace_id`, `dataset_id`, `original_text`, `cleaned_text`, `submission_date`, `rating`, `department`, `product`, `source_type`, `sentiment`, `sentiment_score`, `category`, `extracted_topics`, `priority`, `priority_score`, `priority_reasoning`, `created_at`.
- Errors: `400` with detail `"Feedback text must contain at least 3 characters and alphanumeric content."` when validation fails; `422` from Pydantic for a bad rating or missing workspace.
- Known limitation: the id is second-granular, so two submissions in the same second collide on the primary key. On Supabase the insert fails silently (`except Exception: pass`, line 76) and the record survives only in memory.

#### `GET /api/feedback`
- Query: `workspace_id` (required), `dataset_id`, `sentiment`, `category` (`"all"` treated as absent), `priority`, `search`, `limit` (default 50), `offset` (default 0).
- Behaviour: filters the **in-memory store only** (`RECORDS_STORE`), then slices `[offset : offset+limit]`. `search` matches `original_text` and any extracted topic, case-insensitively.
- Response `200`: `List[FeedbackRecordResponse]`.
- Important: `workspace_id` is accepted but not used as a filter here (line 114 assigns the whole store), so this endpoint crosses tenants by design-in-code.
- Not sorted, so ordering reflects ingestion order.

### Analysis — `/api/analysis`

All three endpoints share `fetch_records_and_meta(workspace_id, dataset_id)`, which prefers PostgreSQL and falls back to the in-memory store, and **falls back to the entire store when the workspace filter matches nothing** (`analysis.py:34-45`).

#### `GET /api/analysis/overview`
- Query: `workspace_id` (required), `dataset_id`, `time_range` (default `"all"` — **accepted and ignored**).
- Response `200`:
  ```json
  {"workspace_id", "total_feedback", "positive_count", "negative_count", "neutral_count",
   "positive_percentage", "negative_percentage", "neutral_percentage",
   "critical_issues", "total_issues", "resolved_issues", "active_datasets"}
  ```
- Percentages are `round(x / (total or 1) * 100, 1)`, guarding division by zero. `neutral_count` is derived as `total − positive − negative`.
- `dataset_id` filtering also filters issues by substring membership in the issue id (`analysis.py:49`), which generally matches nothing since issue ids are hashes.

#### `GET /api/analysis/categories`
- Query: `workspace_id`, `dataset_id`.
- Response `200`: array of `{"category", "positive", "negative", "total"}` — one entry per distinct category present, in first-encountered order (insertion-ordered dict). No neutral bucket.

#### `GET /api/analysis/sentiments`
- Query: `workspace_id`, `dataset_id`.
- Response `200`: `{"total", "positive", "negative", "neutral", "positive_percentage", "negative_percentage", "neutral_percentage"}`.
- Lines 131-142 are unreachable dead code computing an `average_score` variant of the same payload.

### Trends — `/api/trends`

#### `GET /api/trends/monthly`
- Query: `workspace_id` (required).
- Behaviour: prefers `SELECT submission_date, sentiment WHERE workspace_id = ?`; else the in-memory store filtered by workspace, else the whole store. Groups by `datetime.strftime("%b")` — a **three-letter month abbreviation only**, so September 2024 and September 2025 collapse into one `"Sep"` bucket.
- Response `200`: ordered array by the fixed sequence `Sep, Oct, Nov, Dec, Jan, Feb, Mar, Apr, May, Jun, Jul, Aug`, each `{"month", "positive", "negative", "neutral"}`. Months absent from the data are omitted. If no row parsed, the discovered keys are emitted in whatever order they were found.

#### `GET /api/trends/compare`
- Query: `workspace_id`, `dataset_a`, `dataset_b` (both required strings, not necessarily ids — the UI sends `"sep"` and `"nov"`).
- Behaviour: reads **only** `RECORDS_STORE`. A record belongs to cohort A when `dataset_a` appears in its `dataset_id` (lowercased) or in its `submission_date`. If either cohort is empty, a hard-coded fallback selects records whose date contains `"09"`/`"11"` or whose dataset id contains `"sep"`/`"nov"`.
- Response `200`:
  ```json
  {"cohort_a": {"name","total_feedback","positive_count","positive_rate","negative_count","negative_rate","neutral_count"},
   "cohort_b": {...},
   "deltas": {"sentiment_shift_percentage","complaint_reduction_percentage",
              "trajectory_direction","executive_verdict","category_breakdown":[
                {"category","count_a","percentage_a","count_b","percentage_b","diff"}]}}
  ```
- `total_a`/`total_b` use `len(...) or 1`, so an empty cohort reports `total_feedback: 1` and `0.0` rates rather than an empty marker.
- `trajectory_direction` ∈ `improving | declining | stable`; thresholds in Business Rules BR6.1.

### Issues — `/api/issues`

#### `GET /api/issues`
- Query: `workspace_id` (required), `status` (optional enum).
- Behaviour: prefers `SELECT * FROM detected_issues WHERE workspace_id = ? [AND status = ?] ORDER BY created_at DESC`; on empty, falls back to the in-memory store filtered by workspace, then to the full store.
- Response `200`: `List[DetectedIssueResponse]` — `id`, `workspace_id`, `title`, `category`, `priority`, `severity` (float 0–10), `status`, `feedback_count`, `first_detected_at`, `latest_reported_at`, `trend_direction` (`increasing|stable`), `action_taken`, `resolved_at`, `created_at`.
- `supporting_feedback_ids` exists on the stored issue but is **not** in the response model, so the linkage to source records is lost at the API boundary.

#### `PATCH /api/issues/{issue_id}`
- Path: `issue_id`.
- Body (`IssueUpdate`): `status`, `priority`, `action_taken` — all optional.
- Behaviour: **in-memory only.** Iterates `ISSUES_STORE` for an id match, mutates in place, stamps `resolved_at` when moving to `resolved`. No Supabase write, so a restart reverts every resolution.
- Response `200`: `DetectedIssueResponse`. Note: `workspace_id` in the response is hard-coded to `"ws-default"` when the stored record lacks one (line 87), and `created_at` falls back to `first_detected_at`.
- Errors: `404` `{"detail": "Issue not found"}`.

### Recommendations — `/api/recommendations`

#### `GET /api/recommendations`
- Query: `workspace_id` (required), `status` (optional).
- Behaviour: **in-memory only**, and **not filtered by workspace** (line 13 takes the whole list; the `workspace_id` only appears as a per-item fallback at line 21).
- Response `200`: `List[RecommendationResponse]` — `id`, `workspace_id`, `issue_id`, `title`, `supporting_evidence`, `related_feedback_count`, `priority`, `suggested_action`, `expected_impact`, `status`, `admin_notes`, `created_at`, `updated_at`.

#### `PATCH /api/recommendations/{rec_id}`
- Path: `rec_id`. Body (`RecommendationUpdate`): `status`, `admin_notes`.
- Behaviour: in-memory mutation plus an `updated_at` stamp.
- Response `200`: `RecommendationResponse`; `404` otherwise.

### Chatbot — `/api/chatbot`

#### `POST /api/chatbot/query`
- Body (`ChatQuery`): `workspace_id` (required), `message` (required), `conversation_id`, `dataset_ids`, `date_filter` — the last three are **accepted and ignored**.
- Behaviour: loads records/issues/datasets via `analysis.fetch_records_and_meta`, then `ChatbotService.answer_query`. Intent selection is first-match-wins over lowercase substrings:
  1. compare — any of `compare`, `september`, `november`, `october`, `difference`, `vs`
  2. complaints — any of `common`, `complaints`, `repeated`, `frequent`, `problems`, `top issues`
  3. status — any of `unresolved`, `critical`, `pending`, `status`
  4. category — any of the five category names or `food`
  5. default — workspace summary
- Response `200`:
  ```json
  {"conversation_id", "reply": "<markdown>",
   "sources_cited": [{"id","type":"feedback|issue","snippet","similarity"}],
   "structured_data": {"total_records_searched": n}, "created_at"}
  ```
- `conversation_id` echoes the request value or mints `conv-<unix seconds>`. `similarity` is the literal `0.92` on every source (`chatbot.py:44`); no similarity is computed. Branch 3 returns an empty `sources_cited`.
- Not a retrieval call: no embedding, no vector query. Branch 1's trailing sentence asserting that Wi-Fi complaints "were mitigated following IT access point upgrades" is a fixed string, not derived from data (`chatbot_service.py:44`).
- Substring matching has false positives — `"vs"` matches any word containing it, so a message about "obvious" issues takes the comparison branch.

#### `GET /api/chatbot/conversations`
- Query: `workspace_id` (required, ignored).
- Response `200`: `List[ChatConversationResponse]` from a one-element module-level `CONVERSATIONS` literal. No conversation is ever persisted, and nothing writes `chatbot_conversations` / `chatbot_messages`.

### Integrations — `/api/integrations`

#### `GET /api/integrations`
- Query: `workspace_id` (required).
- Behaviour: returns items from a module-level `INTEGRATIONS_STORE` filtered by `workspace_id` **or** whenever `workspace_id.startswith("ws-")` (line 71) — which is every real workspace id, so the filter is effectively always true.
- Response `200`: `List[IntegrationResponse]` — `id`, `workspace_id`, `name`, `integration_type`, `target_url`, `api_key`, `webhook_url`, `form_config`, `is_active`, `imported_count`, `last_sync_at`, `created_at`.
- Note: `api_key` is returned in clear text. Seed data contains a live-looking key literal, `lws_live_enterprise_9981` (`integrations.py:42`).

#### `POST /api/integrations`
- Body (`IntegrationCreate`): `workspace_id`, `name`, `integration_type`, `target_url`, `form_config`.
- Behaviour: mints `api_key = f"lws_live_{abs(hash(name)) % 1000000}"` — Python's salted `hash()`, so the key **changes across process restarts** — and `id = f"int-<unix seconds>"`. Appends to the in-memory list only; no Supabase write even though `website_integrations` exists.
- Response `200`: `IntegrationResponse`.
- Not called by the SPA (`Integrations.jsx` has no API import).

#### `POST /api/integrations/crawl`
- Query: `workspace_id` and `url` (both required, as **query** parameters — unusual for a state-changing POST).
- Behaviour: rejects non-`http(s)` schemes with `400`; `httpx.AsyncClient(timeout=10.0, follow_redirects=True)` GET with `User-Agent: AIFeedbackIntelligenceBot/1.0 (+http://lunetron.com)`; non-200 → `400`; parses with BeautifulSoup and collects `blockquote|p|div` whose class matches `review|comment|testimonial|feedback` with 20 < length < 500, falling back to the first five paragraphs of 30–400 characters; analyses up to ten items and appends each to `RECORDS_STORE` with `source_type: "url"` and a synthesised rating of 4 (positive) or 2 (otherwise).
- Response `200`: `{"status", "target_url", "feedback_items_extracted", "message"}`.
- Errors: `500` with `"Scraping failed: <e>"` for any other exception — including its own re-raised `HTTPException` on a non-200 upstream.
- **No robots.txt check despite the UI and docstring claiming one.** No Supabase write.

#### `POST /api/integrations/webhook/{api_key}`
- Path: `api_key` — **never validated or used**.
- Body (`WebhookFeedbackPayload`): `api_key` (required field, duplicating the path parameter), `feedback_text` (required), `rating` (1–5), `category`, `customer_identifier`, `source`.
- Behaviour: runs the full single-record pipeline, then appends to `RECORDS_STORE` with `workspace_id` hard-coded to `"ws-enterprise-01"` and `dataset_id: "ds-webhook-stream"` (lines 195-196). No Supabase write.
- Response `200`: `{"status", "message", "record_id", "sentiment", "priority"}`.
- Security: unauthenticated write into a fixed tenant. Any key — including an empty or guessed one — is accepted.

### Reports — `/api/reports`

#### `POST /api/reports/generate`
- Body (`ReportRequest`): `workspace_id`, `report_type` (`executive_summary|sentiment|category|issues|trends|dataset_comparison`), `dataset_ids`, `time_range`, `format` (`pdf|csv`).
- Behaviour: generates an id and a URL; **builds no report and persists nothing**. `report_type` influences only the title string.
- Response `200`: `{"status", "report_id": "rep-<ts>", "download_url": "/api/reports/download/rep-<ts>?format=&type=", "metadata": {"title", "workspace_name": "Lunetron Enterprise", "generated_at", "format"}}`.
- Not called by the SPA.

#### `GET /api/reports/download/{report_id}`
- Path: `report_id` (any string; not validated against anything).
- Query: `format` (default `pdf`), `type` (default `executive_summary`), `workspace_id` (default `"ws-enterprise-01"`, unused).
- Behaviour: reads the **three in-memory collections unfiltered** (`reports.py:35-37`) and renders.
  - PDF: `ReportGenerator.generate_pdf_report` → ReportLab `SimpleDocTemplate`, letter, 36 pt margins, four custom paragraph styles, a 7-row KPI table, an up-to-eight-row issue table, and up to four recommendation blocks (title, priority, evidence, action, impact).
  - CSV: `ReportGenerator.generate_csv_report` → header plus one row per record, topics joined with `"; "`.
- Response: `200` with `application/pdf` (`Content-Disposition: attachment; filename=Feedback_Intelligence_Report_<id>.pdf`) or `text/csv` (`filename=Feedback_Records_Export_<id>.csv`). **No other status is possible** — no `404` for an unknown id, no auth, no `workspace_id` scoping.
- Note: the PDF interpolates free-text feedback-derived titles into ReportLab paragraph markup without escaping, so a record title containing `<` or `&` can break or corrupt the document.

---

## Shared Response Models

| Model | Fields |
|---|---|
| `FeedbackRecordResponse` | `id`, `workspace_id`, `dataset_id?`, `issue_id?`, `original_text`, `cleaned_text?`, `submission_date`, `rating?`, `department?`, `product?`, `source_type`, `sentiment`, `sentiment_score`, `category`, `extracted_topics[]`, `priority`, `priority_score`, `priority_reasoning?`, `created_at` |
| `DetectedIssueResponse` | `id`, `workspace_id`, `title`, `category`, `priority`, `severity`, `status`, `feedback_count`, `first_detected_at`, `latest_reported_at`, `trend_direction`, `action_taken?`, `resolved_at?`, `created_at` |
| `RecommendationResponse` | `id`, `workspace_id`, `issue_id?`, `title`, `supporting_evidence`, `related_feedback_count`, `priority`, `suggested_action`, `expected_impact`, `status`, `admin_notes?`, `created_at`, `updated_at` |
| `DatasetResponse` | `id`, `workspace_id`, `name`, `file_name?`, `file_type?`, `file_size_bytes?`, `total_records`, `processed_records`, `failed_records`, `duplicate_records`, `time_period?`, `status`, `created_at`, `updated_at` |
| `IntegrationResponse` | `id`, `workspace_id`, `name`, `integration_type`, `target_url?`, `api_key?`, `webhook_url?`, `form_config?`, `is_active`, `imported_count`, `last_sync_at?`, `created_at` |
| `ChatResponse` | `conversation_id`, `reply`, `sources_cited[]` (`id`, `type`, `snippet`, `similarity?`), `structured_data?`, `created_at` |

## Database RPC Surface

The schema exposes one function intended as an API (`supabase_schema.sql:287-322`). No Python code calls it.

```
match_feedback_records(
  query_embedding vector(384),
  match_threshold  double precision,
  match_count      integer,
  target_workspace_id text,
  target_dataset_id   text DEFAULT NULL
) RETURNS TABLE (id text, original_text text, sentiment sentiment_enum,
                 category text, priority priority_enum, similarity double precision)
LANGUAGE plpgsql SECURITY DEFINER
```

Sorts by `embedding <=> query_embedding` (cosine distance), filters `similarity > match_threshold`, limits to `match_count`, honours workspace and optional dataset scope, and ignores rows with a null embedding. Because nothing writes `feedback_records.embedding`, the function returns zero rows against any real dataset.

A second helper, `is_workspace_member(ws_id text) RETURNS boolean`, backs the RLS policies and is not exposed as an endpoint.

## Frontend ↔ API Consumption Map

The SPA reaches 14 of the 31 handlers. Eight handlers have no client at all.

| Endpoint | Client binding | Consuming page |
|---|---|---|
| `POST /api/auth/login` | `authApi.login` — **defined, never called** (auth flows through supabase-js) | — |
| `POST /api/auth/register` | `authApi.register` — defined, never called | — |
| `GET /api/auth/me` | `authApi.getMe` — defined, never called | — |
| `GET /api/workspaces` | `workspaceApi.list` — defined, never called | — |
| `POST /api/workspaces` | `workspaceApi.create` — defined, never called (500 if it were) | — |
| `POST /api/upload/files` | `uploadApi.uploadFiles` | `UploadDatasets` |
| `GET /api/upload/datasets` | `uploadApi.getDatasets` | `DatasetHistory` |
| `POST /api/upload/load-samples` | raw `api.post` (bypasses the upload group) | `UploadDatasets` |
| `POST /api/upload/column-mapping` | `uploadApi.mapColumns` — **no such backend route** | — |
| `POST /api/feedback` | `feedbackApi.submit` | `FeedbackCollection` |
| `GET /api/feedback` | `feedbackApi.list` | `FeedbackAnalysis` |
| `GET /api/analysis/overview` | `analysisApi.getOverview` | `Dashboard` |
| `GET /api/analysis/categories` | `analysisApi.getCategories` | `Dashboard` |
| `GET /api/analysis/sentiments` | `analysisApi.getSentiments` — defined, never called | — |
| `GET /api/trends/monthly` | `trendsApi.getMonthly` | `Dashboard` |
| `GET /api/trends/compare` | `trendsApi.compareDatasets` | `TrendAnalysis` |
| `GET /api/issues` | `issuesApi.list` | `Dashboard`, `IssueDetection` |
| `PATCH /api/issues/{id}` | `issuesApi.update` | `IssueDetection` |
| `GET /api/recommendations` | `recommendationsApi.list` | `Recommendations` |
| `PATCH /api/recommendations/{id}` | `recommendationsApi.update` | `Recommendations` |
| `POST /api/chatbot/query` | `chatbotApi.query` | `Chatbot` |
| `GET /api/chatbot/conversations` | `chatbotApi.getConversations` — defined, never called | — |
| `GET /api/integrations` | `integrationsApi.list` — defined, never called | — |
| `POST /api/integrations` | `integrationsApi.create` — defined, never called | — |
| `POST /api/reports/generate` | `reportsApi.generate` — defined, never called | — |
| `GET /api/reports/download/{id}` | hard-coded `http://localhost:8000/api/reports/download/...` in `Reports.jsx:13` | `Reports` |
| `DELETE /api/upload/clear-samples` | none | — |
| `POST /api/integrations/crawl` | none | — |
| `POST /api/integrations/webhook/{key}` | none (third-party callers only) | — |

## Contract Gaps and Defects

| ID | Gap | Evidence | User-visible effect |
|---|---|---|---|
| API-1 | `POST /api/workspaces` raises `NameError` | `workspaces.py:3,47` | 500 on every call; masked because the SPA never calls it |
| API-2 | `POST /api/upload/column-mapping` does not exist | `frontend/src/services/api.js:39` vs `upload.py` | Silent 404 if invoked; the manual-mapping feature is unreachable |
| API-3 | No endpoint validates a bearer token | all of `routes/` | Any caller reaches any tenant's data by guessing a `workspace_id` |
| API-4 | `GET /api/auth/me` returns a constant | `auth.py:62-70` | Every session resolves to the same identity |
| API-5 | `GET /api/workspaces` is unfiltered | `workspaces.py:33` | Returns every tenant row |
| API-6 | Five read paths ignore `workspace_id` or fall back to whole-store | `feedback.py:114`, `recommendations.py:13`, `reports.py:35`, `analysis.py:34-45`, `issues.py:44-46` | Cross-tenant disclosure |
| API-7 | Mutations on issues and recommendations never persist | `issues.py:74-83`, `recommendations.py:40-46` | Resolutions and accepted actions are lost on restart |
| API-8 | Webhook accepts any key and writes to a fixed tenant | `integrations.py:182-196` | Unauthenticated write path into `ws-enterprise-01` |
| API-9 | Report download hard-codes the host in the client | `Reports.jsx:13` | PDF/CSV export fails against the deployed API |
| API-10 | `GET /health` reports `database_connected` from object construction, not a probe | `database.py:30-34` | A misconfigured key still reports healthy |
| API-11 | `time_range`, `dataset_ids`, `date_filter`, `title`, `is_anonymous`, and `file_size_bytes` are accepted and unused | multiple schemas | Parameters that silently do nothing |
| API-12 | Failure is expressed in the body, never in the status, for uploads | `upload.py:137-148` | A fully failed batch returns `200` |
| API-13 | `ChatSource.similarity` is a constant | `chatbot.py:44` | Citations imply relevance scoring that does not exist |
