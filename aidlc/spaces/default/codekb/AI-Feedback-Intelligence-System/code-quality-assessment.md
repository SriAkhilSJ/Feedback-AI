# Code Quality Assessment

## Verdict at a Glance

| Dimension | Rating | One-line basis |
|---|---|---|
| Readability and naming | **Good** | Consistent Python/JS conventions, self-documenting names, docstrings on every public method, inline comments explaining non-obvious decisions |
| Structure and layering | **Fair** | Clear route → service → analyser direction, undermined by a shared mutable store imported by 9 of 11 routers and one route→route import |
| Error handling | **Poor** | Broad `except Exception: pass` on the write path; request-level success reported for failed work; no error envelope; no request id |
| Test presence | **Absent** | Zero test files, zero test frameworks, zero coverage configuration |
| CI/CD and gates | **Absent** | No `.github/`, no pipeline, no lint or type gate, no `npm ci` in any automation |
| Security | **Poor** | No authentication enforced anywhere; unauthenticated webhook write; cross-tenant read fallbacks; wildcard CORS in development |
| Data integrity | **Poor** | Two unsynchronised stores; non-atomic four-step cloud write; in-memory-only mutations for issues and recommendations |
| Documentation | **Good** | 139-line README, 73-line deployment guide, 486-line commented schema; but README and landing copy overstate unimplemented capability |
| Dead code and duplication | **Fair** | One unreachable block, an unused ML import, four unused npm packages, eleven unused client wrappers, duplicated sample loader |
| Dependency hygiene | **Fair** | Frontend locked, backend unpinned; two Python packages with no functional consumer add ~120 MB |
| **Overall** | **Fair — a strong demonstration prototype, not production-ready** | The pipeline works and is genuinely explainable; everything around it (trust boundaries, tests, gates, persistence consistency) is unfinished |

## 1. Test Coverage

### What exists

Nothing. There is no test file, no test directory, no test runner, and no test dependency in either manifest.

| Artefact | Backend | Frontend |
|---|---|---|
| Test files | 0 | 0 |
| Test framework declared | none — no `pytest`, `unittest`, `hypothesis`, `nose` | none — no `vitest`, `jest`, `@testing-library/*`, `playwright`, `cypress` |
| Test config | none — no `pytest.ini`, `tox.ini`, `setup.cfg`, `pyproject.toml` | none — no `vitest.config.*`, `jest.config.*` |
| Fixtures / factories | 0 | 0 |
| Coverage tool | none | none |
| CI test step | none (no CI) | none (no CI) |
| Script entry | none | `dev`, `build`, `lint`, `preview` — no `test` |

The only executable verification in the repository is `npm run lint` (Oxlint, two rules) and `GET /health` as a Render health check. Neither exercises behaviour.

### What is at risk

The pipeline is a chain of pure functions with clean inputs and outputs — the highest-value, lowest-cost code to test — and it is entirely untested. The highest-value untested behaviours, in order:

1. **`PriorityEngine.calculate_priority` weights and band boundaries** (`priority_engine.py:31-75`). The 0 / 2.5 / 4.0 keyword contribution, the 0.5 / 1.5 / 2.5 frequency contribution, the 10.0 cap, and the 7.5 / 5.0 / 3.0 thresholds are the product's headline trust claim. A boundary table (score exactly 7.5 → critical; 2.99 → low) would be a ten-case test.
2. **`SentimentAnalyzer` rating recalibration and the ±0.05 band** (`sentiment.py:55-67`). Two code paths (VADER present, VADER absent) produce different scores for the same input, and both feed every downstream number.
3. **`TextPreprocessor.is_valid_feedback` boundaries** (`preprocessing.py:27-37`) — three characters of pure punctuation must fail, three of mixed alphanumeric must pass.
4. **`FileProcessor.detect_columns` against real exports** (`file_processor.py:30-69`). The three sample cohorts use deliberately different headers (`feedback_text` / `comment` / `feedback`; `rating` / `stars`), which is a ready-made table-driven test. The unanchored regexes make false positives likely (`DATE_PATTERNS` includes `"time"`, which also matches `timestamp` and `time_period`).
5. **`IssueDetector.cluster_issues` identity stability** (`issue_detection.py:67`) — the same workspace and title must produce the same id across processes; two workspaces with the same title must not collide. The inline comment says this was a real production bug; nothing guards the fix.
6. **`HistoricalAnalyzer.compare_cohorts` thresholds** (`historical_analysis.py:56-64`) — the boundary at exactly 5.0 pp and exactly 10% determines the verdict shipped in the executive report.
7. **`ReportGenerator.generate_pdf_report`** returns a non-empty PDF stream for empty and populated inputs, and survives `<`/`&` in a title (currently it does not — see §8).
8. **Route contract smoke tests** — a FastAPI `TestClient` loop over all 31 handlers would have caught the `WorkspaceRole` `NameError` on `POST /api/workspaces` and the 404 on `/upload/column-mapping`.

### Recommended baseline

| Layer | Tool | Minimum |
|---|---|---|
| Unit | `pytest` + `pytest-cov` | one test per business rule in the Business Overview table (BR1.1–BR8.1) plus boundary tables for BR3.2 and BR6.1 |
| Contract | `pytest` + `fastapi.testclient.TestClient` | every route: one happy path, one validation failure, one dependency-absent path |
| Frontend unit | `vitest` + `@testing-library/react` | the two contexts (session resolution, demo fallback, workspace switch) and `services/api.js` wrapper shapes |
| Frontend smoke | Playwright | the twelve-step demonstration walkthrough in `README.md:124-139`, run headless |

A Build and Test stage on this intent starts from an empty baseline, not a green suite: total = 0, passing = 0, failing = 0, coverage = undefined.

## 2. Linting and Static Analysis

### Frontend

`oxlint` 1.94.0 with `frontend/.oxlintrc.json`:

```json
{ "plugins": ["react", "oxc"],
  "rules": { "react/rules-of-hooks": "error",
             "react/only-export-components": ["warn", { "allowConstantExport": true }] } }
```

Wired to `npm run lint`. Two rules over two plugins is a minimal configuration — no correctness rule set, no `import` plugin, no accessibility plugin, and no formatter (no Prettier config anywhere). Nothing invokes it in automation.

### Backend

**No linter, formatter, or type checker is configured.** No `ruff`, `flake8`, `pylint`, `black`, `isort`, `mypy`, `pyright`, no `setup.cfg`, no `pyproject.toml`, no `tox.ini`. Style is consistent by convention rather than enforcement, and consistency is good — but nothing prevents drift, and unused-import classes of defect survive (see §6).

Type hints are present and largely complete on signatures, but nothing verifies them. Because FastAPI consumes the annotations at runtime for validation and OpenAPI, an incorrect hint becomes an incorrect API contract rather than a silent bug — which is a partial safety net, not a substitute for a checker.

## 3. CI/CD

**There is no pipeline.** `.github/` does not exist. No `.gitlab-ci.yml`, `Jenkinsfile`, `azure-pipelines.yml`, `bitbucket-pipelines.yml`, or `.circleci/config.yml`.

What exists instead is declarative hosting:

| File | Platform | What it does |
|---|---|---|
| `render.yaml` | Render Blueprint | One free Python web service at `rootDir: backend`, build `pip install --upgrade pip && pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/health`, `PYTHON_VERSION 3.11.9`, `ENVIRONMENT production`, five `sync: false` secrets |
| `frontend/vercel.json` | Vercel | Rewrite all non-asset paths to `/index.html` |

Consequences:

- **Nothing gates a merge.** A commit that makes the app fail at import deploys to Render and only surfaces when the health check fails minutes later. A commit that breaks a page ships to Vercel immediately.
- **The health check is weak.** `GET /health` reports `database_connected` from client construction, not a query, so a wrong key passes.
- **No build cache control.** `pip install` re-resolves every dependency on every deploy (no lockfile), so two deploys of the same commit can differ.
- **No preview environments, no rollback automation, no staged promotion.** Rollback is "push a revert".

The minimum viable pipeline for this repository is a single job on push and pull request: `pip install -r requirements.txt` → `ruff check` → `pytest` → `npm ci` → `npm run lint` → `npm run build`. Every step is already runnable by hand.

## 4. Error Handling

This is the weakest dimension, and the weakness is systemic rather than incidental. Four patterns recur.

### Pattern A — suppress and degrade

```python
try:
    res = db.table("workspaces").select("*").execute()
    return res.data or []
except Exception:
    pass
return MOCK_WORKSPACES
```
Seen in `workspaces.py:32-37`, `analysis.py:30-31`, `upload.py:161-162`, `trends.py:21-22`, `issues.py:41-42`. Intent: never fail a demo. Cost: an authentication failure, a schema drift, and a network partition are indistinguishable, and the caller receives plausible-looking substitute data.

### Pattern B — swallow the write

```python
except Exception as e:
    logger.warning(f"Could not persist dataset and records to Supabase: {e}")
```
`upload.py:134-135` — a partially written cohort (datasets committed, records failed) still returns `{"status": "success"}` and the UI renders success cards. `feedback.py:76-77` is worse: `except Exception: pass` with no log at all, so a failed insert leaves no trace anywhere.

### Pattern C — failure in the body, `200` on the wire

`upload.py:137-148` returns `{"status": "failed", "filename": ..., "error": ...}` inside a `200` array. A client that only inspects HTTP status treats a total failure as success. There is no monitoring signal for a failed ingestion.

### Pattern D — exception re-wrapping that loses the cause

`integrations.py:178-180` catches everything and returns `500` with `f"Scraping failed: {str(e)}"`, including the `HTTPException(400)` it raised itself three lines earlier for a non-200 upstream — so a legitimate `400` reaches the client as a `500`. `auth.py:26` and `:50` discard the Supabase message (`"Invalid credentials or authentication error"`), destroying the one signal that would distinguish "wrong password" from "project paused".

### Absent error infrastructure

- No custom exception class, no error code vocabulary, no `{"error": {"code", "message", "details", "requestId"}}` envelope. Errors are FastAPI's default `{"detail": ...}` — a string for `HTTPException`, a list of field objects for validation failures. A client cannot branch on error type.
- No global exception handler; an unhandled exception yields a bare `500` with no body.
- No request id, correlation id, or trace id anywhere, so nothing in a log line can be tied to a user report.
- No retry, timeout, or circuit breaker on the Supabase client. A slow database blocks the single worker.
- Only one genuinely async boundary (`httpx` scrape with a 10 s timeout); every other handler performs blocking I/O inside `async def`, serialising under concurrency.

### Silent-degradation chain worth naming

Because `sentiment.py:8-14` swallows the VADER download failure, a network-isolated deployment silently switches to a 9-word positive / 10-word negative substring heuristic. That changes every `sentiment`, every `priority_score`, every `priority`, every clustered issue, every recommendation, and every trend number — with one `logger.warning` at startup and nothing in any API response to indicate it. A consumer has no way to know which algorithm produced the numbers it is reading.

## 5. Security

The application has an authentication UI, an authentication data model, an RLS policy set, and an auth service — and **no enforcement point**. That gap is the dominant security finding.

| ID | Finding | Severity | Evidence |
|---|---|---|---|
| SEC-1 | **No request authentication.** No route declares a security dependency, nothing parses the `Authorization` header, and `SUPABASE_JWT_SECRET` is loaded and never used. The SPA sends a bearer token that is discarded | Critical | all of `routes/`; `config.py:32`; `api.js:13-19` |
| SEC-2 | **Client-supplied tenant identity.** `workspace_id` arrives as a query/form parameter and is trusted. Any caller can read or write any tenant by naming it | Critical | every tenant-scoped handler |
| SEC-3 | **Cross-tenant read fallbacks.** When the tenant filter yields nothing, five read paths return the whole store: `analysis.py:34-45`, `issues.py:44-46`, `chatbot_service.py:19-20`; `feedback.py:114` and `recommendations.py:13` never filter at all | Critical | as cited |
| SEC-4 | **Unauthenticated write path.** `POST /api/integrations/webhook/{api_key}` never validates the key and hard-codes `workspace_id: "ws-enterprise-01"` | Critical | `integrations.py:182-196` |
| SEC-5 | **Service-role key used for all backend traffic**, bypassing the RLS policies that are the only implemented isolation mechanism | High | `database.py:13`; `README.md:117` |
| SEC-6 | **Wildcard CORS with credentials** when `ENVIRONMENT` is anything other than the literal `"production"` — the default | High | `main.py:37-38` |
| SEC-7 | **Committed credential-shaped literal** in seed data (`lws_live_enterprise_9981`) | Medium | `integrations.py:42` |
| SEC-8 | **Unrestricted outbound server-side request.** Any operator-supplied URL is fetched with `follow_redirects=True` and no allow-list — an SSRF primitive against the Render host's network position | High | `integrations.py:118-125` |
| SEC-9 | **API keys minted from Python's salted `hash()`** — the key changes on every process restart, so a configured external webhook breaks silently on redeploy | Medium | `integrations.py:78` |
| SEC-10 | **Unescaped free text in ReportLab markup** — a generated title containing `<`, `>` or `&` can corrupt or alter the PDF document structure | Low | `report_generator.py:73,112,135` |
| SEC-11 | **No input size limit enforced.** `MAX_UPLOAD_SIZE_MB` is read and never applied; any file size is parsed into memory | Medium | `config.py:40`; `upload.py:31` |
| SEC-12 | **No rate limiting** on any endpoint, including the unauthenticated webhook and the outbound scraper | Medium | — |
| SEC-13 | **`SECURITY DEFINER` functions** (`match_feedback_records`, `is_workspace_member`, `handle_new_user`) run with elevated rights; the first takes a caller-supplied workspace id and is executable by `anon` per `grant_permissions.sql:18` | Medium | `supabase_schema.sql:303,342,480` |
| SEC-14 | **Secrets in a gitignored `.env` on disk** with a live service-role key; safe as configured, but one `git add -f` or an unsanitised archive away from disclosure | Medium | `backend/.env` present |
| SEC-15 | **PII exposure route** — `GET /api/reports/download/{id}` exports every record (including `customer_identifier` and raw feedback text) to any caller, with no tenant scope and no redaction | High | `reports.py:27-58` |

### What is implemented well

- **RLS policies are real and comprehensive** — 20 policies across all 11 tables, all anchored on `auth.uid()` through a `SECURITY DEFINER` helper, with `INSERT ... WITH CHECK` and `UPDATE ... USING` split correctly (`supabase_schema.sql:326-446`). The policy set is better than the application that sits in front of it.
- **No secrets in source** except the one demonstration key literal. `.env` is ignored and `.env.example` carries placeholders only.
- **The browser holds only the publishable key** (`frontend/.env.example:4-5` explicitly says never to expose the secret key), and `supabaseClient.js:9-10` refuses to initialise against placeholder values.
- **Input validation at the boundary** is genuinely used: `Field(min_length=...)`, `Field(ge=1, le=5)`, `EmailStr`, and closed `Enum` types are on every request model.
- **No `eval`, no `exec`, no `pickle`, no shell invocation** from user input; the one subprocess-shaped sweep (the scraper) is an HTTP client.
- **No SQL string construction** — PostgREST builder methods only, so injection is structurally unlikely. The one interpolated SQL-adjacent surface is the `f"{workspace_id}:{title}"` md5 input, which is a hash pre-image, not a query.

## 6. Dead Code, Duplication, and Unused Surface

| ID | Item | Location | Note |
|---|---|---|---|
| DEAD-1 | Unreachable block after `return` | `analysis.py:131-142` | 11 lines computing an `average_score` variant that can never execute |
| DEAD-2 | `TfidfVectorizer` imported, never instantiated | `topic_extraction.py:3` | Carries `scikit-learn` + `scipy` into the deployment |
| DEAD-3 | `ColumnMappingRequest` never consumed; endpoint never defined | `schemas/datasets.py:34`; `api.js:39` | Manual column-mapping feature is unreachable from both ends |
| DEAD-4 | Eleven client wrappers never called | `api.js` — `authApi`×3, `workspaceApi`×2, `getSentiments`, `getConversations`, `integrationsApi`×2, `reportsApi.generate`, `mapColumns` | The auth/workspace groups describe an integration that never happened |
| DEAD-5 | Four unused npm runtime packages | `clsx`, `tailwind-merge`, `@supabase/ssr`, `react-is` (indirect) | No `cn()` helper exists |
| DEAD-6 | `@types/react`, `@types/react-dom` | `package.json:30-31` | No TypeScript in the project |
| DEAD-7 | Vite template residue | `src/App.css`, `src/assets/react.svg`, `src/assets/vite.svg`, `index.html` title `frontend`, `package.json` name/version | Cosmetic but signals an unfinished build config |
| DEAD-8 | Unused imports across routes and schemas | `feedback.py:1` (`Query`), `analysis.py:3` (`Counter`), `upload.py:3` (`BackgroundTasks`, `HTTPException`), `database.py:1` (`os`), `auth.py:1` (`Depends`), `chatbot.py:3` (`Optional`), many unused Lucide icons in JSX | A linter would have caught all of these |
| DEAD-9 | Unused settings fields | `SUPABASE_JWT_SECRET`, `LLM_PROVIDER`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `MAX_UPLOAD_SIZE_MB` | Read into `Settings`, referenced nowhere |
| DEAD-10 | Unused schema elements | `feedback_records.embedding`, `idx_feedback_records_embedding`, `match_feedback_records()`, `chatbot_conversations`, `chatbot_messages`, `analysis_jobs` | No writer and no reader in Python |
| DUP-1 | Sample-loading logic implemented twice | `upload.py:184-221` vs `data_store.py:11-45` | Different path-resolution order; both call `process_dataset` with the same three files |
| DUP-2 | Dual-store guard copied into 9 routers | `auth`, `workspaces`, `upload`, `feedback`, `analysis`, `trends`, `issues`, `recommendations`(none), `chatbot`(via analysis) | ~10 lines each, subtly different (`if res.data:` presence varies) |
| DUP-3 | Table names and column lists duplicated | ~8 route modules | No repository seam, so a schema change is an N-site edit |
| DUP-4 | Three independent domain vocabularies | `categorization.DOMAIN_TAXONOMY` (10), `topic_extraction.CANONICAL_TOPIC_PATTERNS` (9), `recommendation_engine.ACTION_PLAYBOOK` (6) | Four classifier categories receive no specific recommendation |
| DUP-5 | Chart-shaping logic repeated | `Dashboard.jsx` and `TrendAnalysis.jsx` | No shared formatter |
| DUP-6 | Tailwind class strings re-typed across 15 pages | `frontend/src/pages/*` | No shared UI primitives layer |

## 7. Data Integrity

| ID | Issue | Evidence | Effect |
|---|---|---|---|
| DATA-1 | **Two sources of truth.** Four module-level collections sit beside PostgreSQL, and four endpoints read only the collections | `data_store.py:6-9`; `recommendations.py:13`, `issues.py:74`, `trends.py:74`, `reports.py:35-37` | After a restart the dashboard shows cloud data while Recommendations, Issues-PATCH, Trends-compare, and Reports show the auto-seeded demonstration cohorts |
| DATA-2 | **Import-time seeding** re-creates demonstration data on every boot | `data_store.py:48` | A production instance always starts with 142 synthetic records in memory |
| DATA-3 | **Non-atomic four-step cloud write** | `upload.py:49-132` | A failure after the dataset insert leaves a dataset row pointing at records that do not exist |
| DATA-4 | **Ingestion can double-count** — the local store is append-only and `POST /load-samples` is repeatable | `upload.py:184-221`; `data_store.py:41-43` | Calling the demo loader twice doubles every record; the UI does `window.location.reload()` afterwards, hiding it |
| DATA-5 | **Second-granular ids** collide | `feedback.py:34` (`fb-direct-<ts>`), `integrations.py:79` (`int-<ts>`), `:153` (`fb-url-<ts>-<n>`), `:194` (`fb-hook-<ts>`) | Two submissions in the same second produce one row on Supabase (silently) and two in memory |
| DATA-6 | **In-memory-only mutations** for the two operator workflows | `issues.py:74-83`; `recommendations.py:40-46` | Every resolution and every accepted action reverts on restart or on hitting another Render instance |
| DATA-7 | **`DELETE /clear-samples` clears all tenants** | `upload.py:226-229` | `workspace_id` is accepted and ignored |
| DATA-8 | **Empty-cohort arithmetic masks absence** | `historical_analysis.py:16-17` (`or 1`) | An empty cohort reports `total_feedback: 1` and `0.0%` rather than signalling no data |
| DATA-9 | **`severity` and `priority` can disagree** | `issue_detection.py:53-60` | Severity uses group mean (+1.5 elevation); priority is recomputed from a fixed `-0.7` and the first record's text |
| DATA-10 | **Month grouping collapses years** | `trends.py:35` (`%b`) | Sep 2024 and Sep 2025 share a bucket |
| DATA-11 | **Cohort selection by substring** | `trends.py:76-87`; `chatbot_service.py:31-32` | Matches on `"sep"`, `"09"`, `"nov"`, `"11"` anywhere in id or date; falls back to a hard-coded default cohort on failure |
| DATA-12 | **No transaction, no idempotency key** on any write | every POST | A client retry after a timeout duplicates the work |
| DATA-13 | **Schema is unversioned and hand-applied** | `supabase_schema.sql` | Two environments can diverge with no detection |
| DATA-14 | **`feedback.issue_id` is never populated** | no writer anywhere | The schema's record→issue link is permanently null, so per-issue evidence cannot be queried |

## 8. Documentation Quality

### Strengths

- **`README.md` (139 lines)** covers purpose, the full stack, an annotated directory tree, local setup for both tiers, Supabase bootstrap, the key-vs-attribute convention (why app ids are `TEXT` and auth ids `UUID`), the upsert-not-insert rule and its rationale, and an eight-step evaluation walkthrough with expected numbers.
- **`DEPLOY.md` (73 lines)** explains the *reason* for the two-host split (317 MB vs the 250 MB Vercel limit), the Render Blueprint steps, the exact env matrix per host, the CORS trap when adding a custom domain, and local development. It is the most useful document in the repository.
- **`supabase_schema.sql` (486 lines)** is sectioned and numbered, comments each table's purpose and each enum's semantics, explains the `DO $$ ... EXCEPTION WHEN duplicate_object` idiom, documents the HNSW index's optionality, and carries `SECURITY DEFINER` rationale. The RLS block is organised per table with intent-naming policy titles.
- **Docstrings** on every public service method, each stating purpose and, where relevant, the algorithm's shape (e.g. `priority_engine.py:23-26` "Calculates a transparent priority score (0.0 to 10.0), priority category, and human-readable justification").
- **Inline comments that record decisions, not mechanics.** The best examples: `config.py:16-18` (why `ALLOWED_ORIGINS` is `str`), `issue_detection.py:63-66` (why md5 rather than `hash()`, and why the workspace prefix prevents upsert collisions), `upload.py:89-92` (why issue upserts use `ignore_duplicates`), `chatbot.py:28-29` (why the chatbot prefers the persistent store over the auto-seeded cohorts). These are the comments that matter — they preserve reasoning that would otherwise be lost.

### Weaknesses

- **Advertised capability exceeds implemented capability.** `README.md:16-17` claims "TF-IDF topic extraction", "pgvector vector embeddings (384-dimensional cosine distance)", and a "grounded RAG conversational assistant". None of the three runs: `TfidfVectorizer` is imported and never used, no embedding is ever written, and the assistant is keyword-intent routing. `Landing.jsx:167` repeats "TF-IDF key phrases" to end users, and `Landing.jsx:110` advertises "pgvector RAG". `Integrations.jsx:75` promises robots.txt validation that `integrations.py` does not perform. This is the most consequential documentation defect in the repository, because a reader will build on a retrieval layer that does not exist.
- **`frontend/README.md` is the untouched Vite template** (16 lines about React Compiler and Oxc plugins) and describes nothing about this application.
- **No architecture decision record anywhere.** The high-value decisions — dual store, deterministic issue identity, rule-based-over-ML, LLM deferral, host split — are recoverable only from inline comments and, in two cases, only from `DEPLOY.md`.
- **No API documentation beyond `/docs`.** The OpenAPI surface is auto-generated and unannotated (no `summary`/`description` beyond docstrings, no response examples, no error documentation), and nothing states which endpoints are tenant-scoped versus global.
- **No operational runbook.** No document covers what to do when Render sleeps, when a cohort write partially fails, when the Supabase project pauses, or how to reseed a workspace.
- **No contribution guide, no code-of-conduct, no license file.**
- **`Blueprint.html`** is a 21 KB static design document with no index, no link from the README, and no statement of whether it is current or historical.

## 9. Maintainability and Complexity

### Positive

- **Small, single-purpose modules.** The largest service is `file_processor.py` at 232 lines and it is a genuine orchestrator; the median service is ~70 lines. No file exceeds 250 lines in the backend. The largest frontend file is `Dashboard.jsx` (21.7 KB) and it is one page component.
- **Pure functions.** Every analyser takes plain data and returns plain data — no I/O, no globals read at call time, no clock dependency beyond `datetime.utcnow()` in id construction. This is the ideal shape for testing and for reasoning.
- **Naming is self-documenting** end to end: `cluster_issues`, `compare_cohorts`, `calculate_priority`, `detect_columns`, `generate_recommendations`, `init_default_samples_if_empty`. No abbreviations, no cryptic locals.
- **Deep nesting is rare.** Cyclomatic complexity is low in most functions; the highest is `FileProcessor.process_dataset` (a per-row loop with four nested try/if blocks) and `integrations.crawl_website_feedback`, both of which remain readable.

### Negative

| ID | Concern | Evidence |
|---|---|---|
| MAINT-1 | **Shared mutable global state is the architectural centre of gravity.** Four module-level lists imported by 9 routers, mutated in place, never scoped, never locked, never reset. This single choice blocks multi-worker deployment, test isolation, and consistency between endpoints | `data_store.py:6-9`; `init_default_samples_if_empty()` at line 48 |
| MAINT-2 | **Import-time side effects** — three of them. `data_store.py:48` ingests data files; `sentiment.py:9` downloads a corpus over the network; `database.py:10-20` constructs a client. Any import of the package is observable, slow, and network-dependent | as cited |
| MAINT-3 | **No substitution seam.** Analysers are referenced as `ClassName.method` at every call site. Introducing a real embedding step, a different sentiment model, or a test double means editing call sites | `file_processor.py:8-14`; `issues.py:4`; `integrations.py:11-15` |
| MAINT-4 | **Two stores, one interface-less boundary.** Callers must remember which of the two each endpoint prefers. The knowledge lives in each handler and is documented nowhere | `analysis.py:14-51` vs `recommendations.py:13` |
| MAINT-5 | **Route→route import** | `chatbot.py:7` importing `analysis.fetch_records_and_meta` |
| MAINT-6 | **`async def` around blocking I/O** — one worker, blocked event loop per request | every handler except the `httpx` call |
| MAINT-7 | **Frontend page duplication** — the fetch-effect-guard pattern is re-implemented in 10 pages with inconsistent dependency arrays (`[currentWorkspace]` object identity vs `[currentWorkspace?.id]`) and inconsistent empty/loading/error handling | `Dashboard`, `FeedbackAnalysis`, `IssueDetection`, `TrendAnalysis`, `Recommendations`, `DatasetHistory` |
| MAINT-8 | **No generated API client or shared types** — the contract is hand-maintained and already drifted on three paths | see `api-documentation.md` API-1..API-13 |
| MAINT-9 | **Frontend tenant list is fiction** — three hard-coded workspaces and four hard-coded members, never fetched, yet structurally load-bearing for every page's request parameters | `WorkspaceContext.jsx:7-44` |
| MAINT-10 | **Unpinned backend dependencies** — no lockfile, differing Python minors between local and Render | `requirements.txt`; `render.yaml:12`; `venv/pyvenv.cfg` |
| MAINT-11 | **Unbounded lists** — the in-memory collections grow without limit for the process lifetime; a long-running instance accumulates every record ever uploaded | `data_store.py:6-9` |
| MAINT-12 | **No observability** — stdout logging only, no request id, no metrics, no traces, no error aggregation. A production incident is diagnosable only by reproducing it | `main.py:20-23` |

### Function-size and file-size profile

| File | Lines | Assessment |
|---|---|---|
| `backend/app/services/file_processor.py` | 232 | Largest backend module; a legitimate orchestrator, but `process_dataset` alone spans 145 lines and would benefit from extracting the per-row analysis into a `_analyse_row` function |
| `backend/app/routes/upload.py` | 230 | Two responsibilities (batch ingestion, sample management) plus a 90-line Supabase write block that belongs in a repository |
| `backend/app/routes/integrations.py` | 220 | Three unrelated responsibilities (CRUD, scraping, webhook) in one module |
| `backend/app/routes/feedback.py` | 157 | Two handlers, both substantial |
| `backend/app/services/report_generator.py` | 170 | Mostly declarative ReportLab style configuration — appropriate |
| `frontend/src/pages/Dashboard.jsx` | ~21.7 KB | Largest frontend file; four charts plus KPI tiles plus filters; would benefit from splitting the four chart blocks into components |
| `frontend/src/pages/Landing.jsx` | ~14.4 KB | Marketing composition; acceptable |
| `frontend/src/pages/Settings.jsx` | ~12.9 KB | Three tabs in one file; extractable |

No god classes, no files >500 lines, no functions with deep nesting. Complexity is not the problem; state and trust boundaries are.

## 10. Technical Debt Register

Prioritised by blast radius. Severity is the impact if a change touches this area; effort is the estimated remediation size.

| ID | Debt | Severity | Effort | Fix |
|---|---|---|---|---|
| TD-1 | No authentication or authorisation enforced on any endpoint | Critical | M | FastAPI dependency verifying the Supabase JWT against `SUPABASE_JWT_SECRET` (already in settings), resolving workspace membership, replacing the `workspace_id` trust parameter |
| TD-2 | Five read paths return cross-tenant data on an empty filter | Critical | S | Delete the whole-store fallbacks; return an empty result |
| TD-3 | Unauthenticated webhook into a fixed tenant | Critical | S | Validate the path key against `website_integrations.api_key`, resolve `workspace_id` from the row, reject unknown keys with `401` |
| TD-4 | Two unsynchronised stores | High | L | One repository interface with two implementations (Postgres, in-memory demo); make every endpoint go through it |
| TD-5 | In-memory-only mutations for issues and recommendations | High | S | Add the missing PostgREST `update`/`upsert` calls; they are already modelled by the schema |
| TD-6 | Zero tests | High | M | Start with pure-function unit tests for the four analysers, then a `TestClient` smoke loop over all 31 routes |
| TD-7 | No CI pipeline | High | S | One job: install → `ruff` → `pytest` → `npm ci` → `npm run lint` → `npm run build` |
| TD-8 | Advertised retrieval and RAG capability does not exist | High | M | Either write embeddings at ingestion and call `match_feedback_records`, or delete the column/index/function and correct the README and landing copy |
| TD-9 | `POST /api/workspaces` raises `NameError` | High | XS | Import `UserRole` and use it (one-word fix); add a route smoke test |
| TD-10 | Report export targets `localhost` from the client | High | XS | Use `reportsApi` / `VITE_API_BASE_URL` |
| TD-11 | Unrestricted outbound scrape (SSRF) | High | S | Domain allow-list or explicit confirmation, `robots.txt` fetch, IP-range guard, response size cap |
| TD-12 | `except Exception: pass` on the write path | Medium | S | Log with context and surface a per-file status the UI can render |
| TD-13 | Import-time network and filesystem side effects | Medium | S | Move seeding behind an explicit `init()` called from a FastAPI lifespan handler; make the VADER download lazy or vendored |
| TD-14 | Unpinned Python dependencies | Medium | S | Adopt `pip-compile` or `uv lock`; pin `requirements.txt` fully |
| TD-15 | `scikit-learn`/`numpy` retained for one unused import | Medium | XS | Delete `topic_extraction.py:3`; drop the requirement; the Render bundle shrinks materially |
| TD-16 | Four unused npm runtime packages | Low | XS | `npm uninstall clsx tailwind-merge @supabase/ssr` |
| TD-17 | Eleven unused API client wrappers and one dead path | Low | S | Remove, or implement `/upload/column-mapping` |
| TD-18 | Route→route import for the shared read helper | Low | S | Extract `fetch_records_and_meta` into a read service |
| TD-19 | Three independently maintained vocabularies | Medium | S | One `taxonomy.py` owning categories, topics, and playbook coverage |
| TD-20 | Hard-coded tenant list in the frontend | Medium | S | Fetch from `GET /api/workspaces` once that endpoint is membership-scoped |
| TD-21 | Unescaped text in ReportLab markup | Low | XS | `xml.sax.saxutils.escape` on interpolated strings |
| TD-22 | Second-granular ids | Low | XS | `uuid4()` or `secrets.token_hex` |
| TD-23 | `%b` month grouping across years | Low | XS | `strftime("%Y-%m")` with a year-aware label |
| TD-24 | No linter or formatter on the backend | Low | XS | `ruff` + `black` with a `pyproject.toml`, wired into CI |
| TD-25 | Vite template residue | Low | XS | Delete `App.css`, `react.svg`, `vite.svg`; set the real `title` and package name |
| TD-26 | Unused settings fields and unused schema tables | Low | S | Remove or implement; `analysis_jobs` in particular should be written by ingestion if it is kept |
| TD-27 | Dead block in `analysis.py:131-142` | Low | XS | Delete |
| TD-28 | Duplicated sample loader | Low | XS | Keep one implementation, call it from both places |

## 11. What Is Genuinely Good

Recording strengths matters as much as recording debt, because a change that discards them will make the codebase worse.

1. **The pipeline is real, complete, and explainable end to end.** A CSV goes in, typed and scored records come out, they cluster into issues, each issue gets a recommendation, and every number traces to a rule in source. Many products claiming "AI analytics" cannot make that statement.
2. **The priority algorithm is honest.** Weighted components (≤3.5 sentiment + ≤4.0 severity keywords + ≤2.5 frequency, capped at 10.0) with published thresholds and a human-readable justification string per record. This is the most defensible design decision in the repository.
3. **Deterministic, tenant-scoped issue identity.** `md5(workspace:title)` with `ignore_duplicates` upserts is exactly the right primitive for "a recurring complaint must merge, not duplicate, and must never lose its resolution status" — and the inline comment records why the obvious alternatives fail.
4. **The RLS policy set is thorough.** Twenty policies anchored on `auth.uid()` via a `SECURITY DEFINER` helper, with correct `WITH CHECK` / `USING` separation. The database is ready for the authentication the application has not yet wired.
5. **Column auto-detection is a genuine usability feature** and is validated by its own sample data: the three cohorts use three different header vocabularies, and all three load without configuration.
6. **The offline-degradation mode is a real engineering achievement.** With no `.env` at all, backend and frontend both start and the full twelve-screen flow is explorable. That is why this repository is demonstrable, and it is a deliberate design rather than an accident.
7. **Documentation quality is well above this project's weight class** — README, DEPLOY, and the annotated schema together let a newcomer run and understand the system in under an hour.
8. **Consistency of style.** Two languages, forty-plus backend modules and forty frontend files, and the naming, structure, and formatting hold throughout. That does not happen without discipline.
9. **No accidental complexity.** No DI container, no ORM, no state library, no build pipeline to debug, no monorepo tooling. Every dependency that exists is doing visible work (with the four exceptions catalogued above).
10. **The code states its own reasoning where it counts.** The `ALLOWED_ORIGINS` pydantic quirk, the md5-vs-hash choice, the upsert `ignore_duplicates` rationale, and the chatbot's store-preference comment are all the kind of notes that survive a maintainer change.
