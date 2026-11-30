# Architecture

## Architecture Analysis

### System Overview

The system is a **two-process, three-tier web application** deployed on two independent hosts with a third-party managed backend.

- **Presentation tier** — a React 19 single-page application built by Vite, served statically from Vercel, rewritten to `/index.html` for all non-asset paths (`frontend/vercel.json`).
- **Application tier** — a single FastAPI process served by Uvicorn on Render, exposing 31 HTTP handlers under `/api` plus a root and a health probe.
- **Data tier** — Supabase (hosted PostgreSQL + Auth + PostgREST). The application reaches it through the `supabase` Python client's PostgREST surface — there is no SQL driver, no ORM, and no migration runner in the repository; the schema is applied by hand through the Supabase SQL editor (`README.md:107`).

The application tier additionally holds a **process-local in-memory store** (four module-level collections in `services/data_store.py`) that is populated at import time from the bundled sample cohorts and then mutated by ingestion. This store is not a cache: several endpoints read it *instead of* the database. The resulting topology is best described as a **dual-store application** rather than a clean three-tier stack.

The two hosts are split for a concrete operational reason recorded in `DEPLOY.md:3-5`: the Python dependency set (pandas, scikit-learn, nltk, reportlab) installs to ~317 MB, above Vercel's 250 MB unzipped limit for Python functions. Frontend and backend therefore have no shared build, no shared types, and no generated client — the contract between them is hand-written Axios wrappers on one side and Pydantic models on the other.

### Architectural Style

**Modular monolith with an offline-degradation mode, layered internally by technical role.**

Evidence:

- One deployable unit. `backend/app/main.py` constructs a single `FastAPI` instance and includes eleven routers; there is no service discovery, no inter-process call, and no module that runs in its own process.
- Layering is by technical responsibility, not by domain: `routes/` (HTTP), `schemas/` (validation contracts), `services/` (algorithms). The eleven route modules are split by resource, which gives resource-level cohesion, but each route module reaches directly into shared algorithm modules and into shared global state — there is no service layer that owns transactions, and no repository layer at all.
- The data-access layer is an infrastructure concern rather than an abstraction: every route that needs persistence calls `get_db()` and speaks PostgREST directly, duplicating table names and column lists. Two routes use a shared helper (`analysis.fetch_records_and_meta`), which the chatbot imports across route modules (`routes/chatbot.py:7`) — a route-to-route dependency.
- "Offline degradation" is a first-class mode: when Supabase credentials are absent or the client fails to construct, `database.py` sets `supabase_client = None`, and every consumer checks `is_supabase_connected()` before choosing between the database and the in-memory store. This is why the product is demonstrable with no cloud account, and also why the two stores can disagree.

Not microservices (no network boundary between modules), not serverless (a long-lived ASGI process with module-level mutable state), not event-driven (no queue, no broker, no background worker — `BackgroundTasks` is imported but never used).

### Component Relationships

```mermaid
flowchart TB
    subgraph Browser["Browser — Vercel"]
        SPA["React SPA<br/>15 pages · 2 contexts"]
        ApiClient["Axios client<br/>services/api.js"]
        SupaJs["supabase-js<br/>auth only"]
    end

    subgraph API["FastAPI process — Render"]
        Routers["11 routers<br/>31 handlers"]
        Services["13 analysis services"]
        MemStore["In-memory store<br/>4 module-level collections"]
        Dbadapter["database.get_db()<br/>PostgREST client"]
    end

    subgraph Cloud["Supabase"]
        PG["PostgreSQL<br/>11 tables · pgvector · RLS"]
        Auth["Supabase Auth"]
        RPC["match_feedback_records()"]
    end

    Ext["External websites<br/>and support platforms"]

    SPA --> ApiClient
    SPA --> SupaJs
    ApiClient -->|"HTTP /api/*"| Routers
    SupaJs -->|"signIn / signUp / session"| Auth
    Routers --> Services
    Routers --> MemStore
    Routers --> Dbadapter
    Services -->|"read"| MemStore
    Dbadapter -->|"PostgREST"| PG
    PG --> RPC
    Ext -->|"webhook POST"| Routers
    Routers -->|"httpx GET scrape"| Ext
```

Text fallback: the browser holds the React SPA, which talks to the FastAPI process over HTTP and to Supabase Auth directly over the browser SDK. Inside the FastAPI process, eleven routers call thirteen analysis services and two data sources — the process-local in-memory store and the PostgREST client. The PostgREST client reaches PostgreSQL, which hosts the `match_feedback_records` RPC (never invoked by application code). External websites and support platforms reach the API through the webhook endpoint, and the API reaches external websites outbound through `httpx` during a scrape.

### Layering Inside the API Process

```mermaid
flowchart LR
    subgraph L1["HTTP layer — app/routes/"]
        R1["auth · workspaces"]
        R2["upload · feedback"]
        R3["analysis · trends · issues"]
        R4["recommendations · chatbot"]
        R5["integrations · reports"]
    end
    subgraph L2["Validation — app/schemas/"]
        S["8 Pydantic modules<br/>enums + request/response models"]
    end
    subgraph L3["Algorithms — app/services/"]
        A1["preprocessing → sentiment → categorization"]
        A2["topic_extraction → priority_engine"]
        A3["issue_detection → recommendation_engine"]
        A4["historical_analysis · chatbot_service · report_generator"]
        A5["file_processor — orchestrates A1..A3"]
    end
    subgraph L4["Infrastructure"]
        I1["data_store — in-memory collections"]
        I2["database — PostgREST client"]
        I3["config — pydantic BaseSettings"]
    end

    L1 --> L2
    L1 --> L3
    L1 --> L4
    L3 --> L4
    L3 --> A5
```

Text fallback: routes depend on schemas for validation, on services for algorithms, and on infrastructure for storage. Services depend on infrastructure. `file_processor` is the one orchestrator, composing the four single-record analysers plus clustering and recommendation generation into a batch pipeline. The dependency direction never reverses — no service imports a route, with the single exception of `routes/chatbot.py` importing `routes/analysis.fetch_records_and_meta`.

### Data Flow

```mermaid
flowchart TD
    A["Upload CSV / XLSX / XLS<br/>or seeded sample file"] --> B["FileProcessor.read_dataframe<br/>pandas · UTF-8 then Latin-1"]
    B --> C["detect_columns<br/>header regex → dtype fallback"]
    C --> D{"feedback column<br/>resolved?"}
    D -->|no| E["ValueError<br/>→ per-file status failed"]
    D -->|yes| F["per row: clean_text<br/>→ is_valid_feedback"]
    F -->|invalid| G["failed_records++"]
    F -->|valid| H{"duplicate<br/>in batch?"}
    H -->|yes| I["duplicate_records++"]
    H -->|no| J["sentiment · category · topics · priority"]
    J --> K["IssueDetector.cluster_issues<br/>group by category::primary_topic"]
    K --> L["RecommendationEngine<br/>one playbook action per issue"]
    L --> M["dataset meta + records +<br/>issues + recommendations + summary"]
    M --> N["In-memory store<br/>DATASETS/RECORDS/ISSUES/RECS"]
    M --> O["PostgREST writes<br/>datasets → records (chunks of 50)<br/>→ issues upsert → recommendations upsert"]
    O --> P[("PostgreSQL")]
    N --> Q["Read paths"]
    P --> Q
    Q --> R["Dashboard KPIs · filters · trends<br/>issue queue · recommendations · chat · reports"]
```

Text fallback: bytes enter `FileProcessor.read_dataframe`; the header is profiled to locate the feedback column; each row is normalised, validated, deduplicated within the batch, and scored by four analysers in sequence; the full record set is then clustered into issues and expanded into recommendations. The resulting bundle is written to the in-memory store and, when the client exists, to PostgREST — datasets first, then records in chunks of 50, then issue and recommendation upserts. Read paths then take one of the two stores.

Two properties of this flow matter downstream:

1. **The write to the two stores is ordered and non-atomic.** The in-memory mutation (lines 40-43 of `upload.py`) happens before the PostgREST block (line 47). If the cloud write throws, the `except` at line 134 logs a warning and the request still returns `success` — the data exists locally and not in the cloud.
2. **The read side is asymmetric.** Records and issues are preferentially read from PostgreSQL with an in-memory fallback (`analysis.py:14-51`), while recommendations, issue mutation, cohort comparison, and report generation read the in-memory store exclusively (`recommendations.py:13`, `issues.py:44`, `trends.py:74`, `reports.py:35-37`).

### Request Pipeline

A single middleware is registered: `CORSMiddleware` (`main.py:35-41`). There is no authentication middleware, no request-id middleware, no rate limiter, no exception handler, and no structured logging middleware. The order is: CORS → route handler. Logging is `logging.basicConfig` at INFO with a `%(asctime)s [%(levelname)s] %(name)s` format (`main.py:20-23`), so per-request visibility is limited to whatever each handler chooses to log.

Because no auth dependency is declared anywhere, the effective authorisation model is *ambient*: the SPA attaches `Authorization: Bearer <token>` (`services/api.js:13-19`) and the API ignores it. Every handler that concerns one tenant takes `workspace_id` as a query or form parameter and trusts it.

### Key Design Decisions

| Decision | Choice made | Implication |
|---|---|---|
| **Persistence abstraction** | None — routes speak PostgREST directly | Table and column names are duplicated across ~8 route modules; a schema change is an N-site edit with no compiler help. In exchange, no ORM to learn and no migration tool in the build. |
| **Availability when the cloud is absent** | Dual store, degrade to memory | The product runs with zero configuration, which is why the demo works immediately. The cost is that two read paths can disagree and that process-local state is the source of truth for four endpoints. |
| **Issue identity** | Deterministic content hash, `md5(workspace:title)` | Recurring complaints merge instead of duplicating, and resolution status survives re-ingestion. The cost: a re-worded title creates a new issue (no semantic merging), and titles are generated from only five hard-coded phrases plus a generic fallback (`issue_detection.py:40-50`). |
| **Explainability over accuracy** | Rule-based scoring throughout; no model weights | Every number is retraceable to source, which is the product's trust claim. The cost: category accuracy is bounded by a 12–22 keyword list per domain, and topic extraction degenerates to the first three unique words when no canonical pattern matches. |
| **LLM deferral** | Assistant is deterministic intent routing | Zero inference cost, zero latency, zero hallucination, fully reproducible demo. The cost: the schema, README, and landing page advertise a RAG capability the code does not have; `embedding`, the HNSW index, and `match_feedback_records()` are write-never, call-never. |
| **Host split** | Vercel (SPA) + Render (API) | Necessary — the Python bundle exceeds Vercel's function limit. The cost: cross-origin configuration is a deployment-critical setting (`ALLOWED_ORIGINS`), and `Reports.jsx` hard-codes `localhost` and therefore breaks in this topology. |
| **Tenant isolation** | Enforced in the database only (RLS), not in the application | Tenant boundaries hold for any query issued with a user JWT. They do not hold for the backend, which authenticates with the service-role key that bypasses RLS by design (`README.md:117`), and the app-level fallbacks return cross-tenant data. |
| **Type safety boundary** | Pydantic response models on the server; plain JS on the client | Server contracts are enforced and self-document via `/docs`. The client has no generated types; `FeedbackRecordResponse` and the shapes the pages index into are kept in sync by hand. |
| **Frontend state** | React Context, no store library; workspaces and members are client-local seeds | Minimal dependencies and fast startup. The cost: workspace and member data are not fetched from the API at all (`WorkspaceContext.jsx:7-44`), so the tenant list is fiction the moment a real account exists. |

### Improvement Opportunities

1. **Collapse the dual store into one.** Make PostgreSQL the sole source of truth and turn the in-memory collections into an explicit demo-mode repository behind the same interface. This removes the recommendation/issue/trend divergence and the restart-dependent behaviour in one change.
2. **Introduce a repository seam.** A single module owning table names and query shapes would let the read-asymmetry be fixed once and would make the workspace filter (and its cross-tenant fallback) enforceable in one place.
3. **Add an authentication dependency.** A FastAPI dependency that verifies the Supabase JWT (`SUPABASE_JWT_SECRET` is already in settings and unused) and resolves the caller's workspace memberships would convert `workspace_id` from a trust parameter into a validated claim.
4. **Remove or implement the advertised retrieval path.** Either write embeddings during ingestion and make `match_feedback_records` the assistant's retrieval step, or delete the column, index, function, and marketing claim. Leaving a dead vector path costs a `scikit-learn`/`numpy` dependency tail and misleads every reader.
5. **Make the ingestion write atomic-looking to the caller.** Return a per-file status that reflects the cloud write, and stop swallowing the exception at `feedback.py:76`.
6. **Split `chatbot_service` from route modules.** The assistant currently imports a route function; extracting `fetch_records_and_meta` into a read service removes the only layering inversion.
7. **Extract the duplicated sample-loading path** (`upload.load_sample_datasets` vs `data_store.init_default_samples_if_empty`) into one function.
8. **Add a contract test suite at the route boundary** — the eleven routers have 31 handlers and zero tests; even a FastAPI `TestClient` smoke pass over every route would have caught the `WorkspaceRole` `NameError`.

## Interaction Diagrams

### Business transaction 1 — Ingest a monthly cohort and surface it as issues

The core revenue transaction: an analyst uploads a month of feedback and expects the dashboard, the issue queue, and the recommendation list to reflect it.

```mermaid
sequenceDiagram
    autonumber
    actor Analyst
    participant UI as UploadDatasets.jsx
    participant Client as services/api.js
    participant Route as routes/upload.py
    participant FP as services/file_processor.py
    participant NLP as preprocessing · sentiment · categorization · topics · priority
    participant ID as services/issue_detection.py
    participant RE as services/recommendation_engine.py
    participant Mem as data_store
    participant DB as Supabase PostgREST

    Analyst->>UI: drop 3 files, set cohort tag
    UI->>Client: uploadFiles(FormData)
    Client->>Route: POST /api/upload/files
    loop each uploaded file
        Route->>FP: process_dataset(bytes, filename, workspace_id, period)
        FP->>FP: read_dataframe → detect_columns
        loop each row
            FP->>NLP: clean → validate → dedupe → score
            NLP-->>FP: sentiment, category, topics, priority
        end
        FP->>ID: cluster_issues(records, workspace_id)
        ID-->>FP: issues keyed by md5(workspace:title)
        FP->>RE: generate_recommendations(issues, workspace_id)
        RE-->>FP: one playbook action per issue
        FP-->>Route: dataset + records + issues + recommendations + summary
        Route->>Mem: extend DATASETS / RECORDS / ISSUES / RECOMMENDATIONS
        alt Supabase client present
            Route->>DB: insert dataset row
            Route->>DB: insert feedback_records in chunks of 50
            Route->>DB: upsert detected_issues (ignore_duplicates)
            Route->>DB: upsert recommendations (ignore_duplicates)
            Note over Route,DB: any failure is logged at warning,<br/>the request still reports success
        end
    end
    Route-->>Client: [{status, dataset, summary}]
    Client-->>UI: 200
    UI->>UI: render per-file counts, then reload page
    Note over UI,Mem: a full reload re-runs data_store import-time seeding<br/>and re-reads the cohort from whichever store each route uses
```

Text fallback: the analyst drops files in the UI; the Axios client posts multipart form data; the route loops per file into `FileProcessor.process_dataset`, which reads the frame, auto-detects columns, scores every row through four analysers, clusters the negatives into issues, and expands each issue into a recommendation. The route then writes the bundle to the in-memory store and, if a Supabase client exists, inserts the dataset, inserts records in 50-row chunks, and upserts issues and recommendations. The response carries per-file counts and the UI reloads the page.

**Ordering and failure properties worth preserving:** the in-memory write precedes the cloud write; the cloud write is wrapped in one broad `except`; issues and recommendations use `ignore_duplicates=True` on conflict so a repeat cohort cannot clear a resolution status; and the identifier of an issue is derived from its generated title, so two different complaints that collapse to the same title merge.

### Business transaction 2 — Ask the assistant to compare two cohorts

```mermaid
sequenceDiagram
    autonumber
    actor Analyst
    participant UI as Chatbot.jsx
    participant Client as services/api.js
    participant Route as routes/chatbot.py
    participant Analysis as routes/analysis.py
    participant CS as services/chatbot_service.py
    participant HA as services/historical_analysis.py
    participant Store as Supabase or data_store

    Analyst->>UI: "Compare September and November feedback"
    UI->>Client: chatbotApi.query({workspace_id, message})
    Client->>Route: POST /api/chatbot/query
    Route->>Analysis: fetch_records_and_meta(workspace_id)
    Analysis->>Store: SELECT feedback_records, detected_issues, datasets
    alt cloud empty or unreachable
        Analysis->>Store: read RECORDS / ISSUES / DATASETS in memory
        Note over Analysis: falls back to the whole store<br/>when the workspace filter matches nothing
    end
    Store-->>Analysis: records, issues, datasets
    Analysis-->>Route: (records, issues, datasets)
    Route->>CS: answer_query(message, workspace_id, records, issues, datasets)
    CS->>CS: lowercase message, test 5 intent branches by substring
    CS->>HA: compare_cohorts(sep_records, nov_records)
    HA-->>CS: positive rate, negative rate, deltas, verdict
    CS-->>Route: {reply: markdown, sources_cited: first 3 sep records}
    Route->>Route: map sources to ChatSource(similarity=0.92)
    Route-->>Client: ChatResponse
    Client-->>UI: render markdown reply + citations
```

Text fallback: the message reaches `POST /api/chatbot/query`; the route first loads records, issues, and datasets through the shared read helper (PostgreSQL preferred, in-memory fallback, whole-store fallback on an empty workspace match); it then hands them to the deterministic assistant, which lowercases the message and takes the first matching intent branch. For a comparison intent it selects September and November cohorts by substring and delegates to `HistoricalAnalyzer.compare_cohorts`, formatting the returned deltas as markdown. Sources are the first three September records and every citation is stamped with a fixed similarity of 0.92.

**Properties worth preserving:** the assistant computes rather than recalls — the numbers in the reply come from the same analyser the Trends page calls, so an answer and a chart cannot disagree; citations are real record ids; and the intent selection is first-match-wins in file order (compare → complaints → status → category → default), so a message containing both "compare" and "critical" takes the comparison branch.

### Business transaction 3 — Resolve an issue and prove the improvement

```mermaid
flowchart LR
    A["Issue queue<br/>GET /api/issues?workspace_id"] --> B["Operator sets status<br/>PATCH /api/issues/{id}"]
    B --> C["ISSUES_STORE mutated<br/>resolved_at stamped"]
    C --> D["Next cohort uploaded<br/>POST /api/upload/files"]
    D --> E["New cluster, fewer negatives<br/>same md5 title → upsert ignores duplicate"]
    E --> F["GET /api/trends/compare<br/>Sep vs Nov"]
    F --> G["HistoricalAnalyzer<br/>positive shift + complaint drop"]
    G --> H{"shift above 5 pp<br/>AND drop above 10 percent?"}
    H -->|yes| I["verdict: Significant Positive Trajectory"]
    H -->|no| J["verdict: Stable or Declining"]
    I --> K["PDF / CSV export<br/>GET /api/reports/download"]
```

Text fallback: the operator closes an issue from the queue; the status change is written to the in-memory store only. A later cohort re-clusters the same complaint, and the upsert's `ignore_duplicates` preserves the resolved status. Cohort comparison then computes the positive shift and complaint drop, crosses two thresholds, and emits the trajectory verdict that the executive report embeds. The chain is intentionally circular — that closure is the product's value claim — but note that the status write is not persisted to PostgreSQL, so the "resolved" state survives only as long as the process does.
