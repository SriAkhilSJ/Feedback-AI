# Reverse Engineering Timestamp

## Run Record

- Date: 2026-11-28
- Commit: d43b96afe2f96f8129de6bdde31e0066feed92c6
- Depth: Standard
- Breadth: full rescan of the application source, configuration, schema, sample data, and project documentation. Snapshot paths: `./`
- Scope: the `backend/` FastAPI application (33 Python modules, 2 SQL files, 1 sample-data generator, 3 demonstration cohorts), the `frontend/` Vite + React application (40 source files across 15 pages, 3 components, 2 contexts, 1 layout, 2 services), the project's configuration and deployment descriptors, and the project's own documentation (`README.md`, `DEPLOY.md`). AI-DLC's own install (`.aidlc/`, `aidlc/`, `.opencode/`, `.agents/`, and the AI-DLC marked sections of `AGENTS.md` and `.gitignore`) was not scanned. Build output, installed dependencies, virtual environments, and tool caches were not opened.
- Mode: read-only. No test, build, or program in the repository was run.
- Artifacts produced: 9 (the code-knowledge base for this repository).

### Coverage notes

- **Deep.** Every hand-written source file in both packages was read in full, including all 11 route modules, all 8 schema modules, all 13 service modules, all 15 pages, both contexts, both service clients, the 486-line PostgreSQL schema, the grants file, both environment examples, both host descriptors, and the local launcher scripts.
- **Shallow.** Styling-only CSS (`frontend/src/App.css`, `frontend/src/index.css`), static image and vector assets, the body content of `Blueprint.html` (a static design document with no runtime role), and the binary `October_Feedback.xlsx` whose column shape was inferred from its generator.
- **Excluded.** `backend/venv/`, `frontend/node_modules/`, `frontend/dist/`, `frontend/.vite/`, `frontend/.vercel/`, `__pycache__/` and `*.pyc` throughout, and AI-DLC's own workspace and install trees.

### Findings that shape reuse

1. The application is a **modular monolith with an offline-degradation mode** built on FastAPI + React, with Supabase (PostgreSQL + Auth + PostgREST) as the only database. There is no ORM, no migration runner, no queue, and no background worker.
2. **Two unsynchronised sources of truth exist.** Four module-level collections in `backend/app/services/data_store.py` are seeded from bundled sample cohorts at import time and are read *instead of* PostgreSQL by four endpoints (recommendations, issue mutation, trend comparison, report download). Any work on persistence, consistency, or concurrency must start here.
3. **Authentication is unimplemented on the server.** No route validates a token; tenant identity arrives as a client-supplied `workspace_id`; and five read paths fall back to returning every stored record. The database's RLS policy set is thorough and unused by the API, which connects with the service-role key.
4. **The advertised retrieval layer does not exist.** `feedback_records.embedding`, the HNSW index, and the `match_feedback_records` RPC have no writer in Python; `TfidfVectorizer` is imported and never called; the "RAG" assistant is five deterministic substring branches with a hard-coded citation similarity. The README and landing page claim all three.
5. **`POST /api/workspaces` is dead on arrival** — `backend/app/routes/workspaces.py:47` references the never-imported name `WorkspaceRole`, so the handler raises `NameError` on every call. The SPA masks this by creating workspaces client-side only.
6. **There are zero tests and zero CI.** `.github/` does not exist; neither manifest declares a test framework; the only automated check in the repository is `npm run lint` (two Oxlint rules) and the Render `/health` probe, which reports client construction rather than database connectivity.
7. **The ingestion pipeline itself is sound and explainable** — a genuine seven-step chain from bytes to clustered issues to evidence-grounded recommendations, with every score traceable to a published weight in `priority_engine.py`. This is the part worth preserving verbatim.

## Scope of Analysis

```yaml
scope_version: 1
kind: full
intent: feedback-mvp
fingerprint: bdd53c95c75b42296d39fe39fc6bade8bf452a0b
analyzed:
  paths:
    - ./
  components:
    - Backend API Application
    - Authentication & Workspace Module
    - Dataset Ingestion Pipeline
    - NLP Analysis Services
    - Issue Detection & Resolution Module
    - Recommendation Engine
    - Historical Trend Analyzer
    - Chatbot Assistant Service
    - Web Integration Module
    - Report Generation Module
    - In-Memory Data Store
    - Supabase Persistence Layer
    - Frontend Single-Page Application
    - Frontend Auth & Workspace Context
    - Frontend API Client
    - Deployment & Runtime Configuration
shallow:
  paths:
    - frontend/src/App.css
    - frontend/src/index.css
    - frontend/src/assets/
    - frontend/public/
    - Blueprint.html
    - backend/sample_data/October_Feedback.xlsx
```
