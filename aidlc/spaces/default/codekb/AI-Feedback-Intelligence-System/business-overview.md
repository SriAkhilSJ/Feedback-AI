# Business Overview

## Business Domain

AI Feedback Intelligence System is a **multi-tenant customer and stakeholder feedback analytics platform**. It belongs to the voice-of-customer / experience-management software category: software that ingests unstructured opinion text arriving from many channels, quantifies it, groups related complaints, and turns the groups into ranked action items.

The repository implements a single deployable product built for **Lunetron Web Services** as an internship project, with a generalised commercial framing. The sample data and in-product copy are aimed at two buyer profiles simultaneously:

| Buyer profile | Workspace in seed data | Feedback subject matter |
|---|---|---|
| Enterprise / SaaS operator | Lunetron Enterprise, CloudCore SaaS | Product quality, support responsiveness, pricing, platform stability |
| Education campus | ABC University Campus Life | Wi-Fi, hostels, canteen, teaching quality, transport, fees |

The shared domain model is channel- and vertical-agnostic: a *feedback record* is free text plus optional rating, category, department, and submitter identifier; a *cohort* is a batch of records attributed to a time period; an *issue* is a cluster of related negatives; a *recommendation* is a proposed remediation with cited evidence.

## Purpose

The system exists to answer four operational questions from raw feedback text without an analyst in the loop:

1. **How is sentiment moving?** — per record and per cohort, on a −1.0 to +1.0 polarity scale.
2. **What is the feedback about?** — a ten-domain taxonomy plus extracted key phrases.
3. **Which complaints recur, and how bad are they?** — semantically grouped issues with a transparent 0–10 severity score and a Critical/High/Medium/Low band.
4. **What should be done, and did it work?** — evidence-grounded recommended actions tracked through Pending → In Progress → Resolved, with cohort-over-cohort delta reporting to prove the effect.

A conversational assistant fronts the same computed metrics so a non-technical stakeholder can ask in prose instead of operating filters.

## Key Functionality

### 1. Multi-channel ingestion
- **Batch upload** — one or many `.csv` / `.xlsx` / `.xls` files in a single request, with automatic semantic column detection (feedback text, date, rating, category, customer identifier) so a new customer's export works without a mapping step. Feedback column detection falls back to the longest-average-length string column when no header keyword matches (`file_processor.py:50-55`).
- **Demonstration cohorts** — three pre-built monthly datasets (September, October, November 2024; 50 / 47 / 45 rows) that load on startup and on demand, designed to show a *before → during → after remediation* narrative.
- **Direct submission** — a single-record intake form with instant analysis returned in the response.
- **Public URL scrape** — fetch an operator-supplied page, extract `blockquote`/`p`/`div` elements whose class matches `review|comment|testimonial|feedback`, fall back to the first five paragraphs, and analyse up to ten items.
- **Inbound webhook** — a JSON endpoint for external support platforms to push feedback in real time.
- **Embeddable widget** — the schema and the settings JSONB support it; the UI only renders a copy-paste snippet.

### 2. NLP and scoring pipeline
Each record passes a fixed seven-step chain: normalise → validate → deduplicate within batch → sentiment (VADER compound, optionally recalibrated by a 1–5 rating) → category (keyword-boundary match against ten domains) → topic extraction (canonical phrase patterns, then a word heuristic) → priority (weighted sentiment intensity, severity keywords, and cluster frequency).

The priority algorithm is deliberately explainable rather than learned. Every score ships with a human-readable justification string (`priority_engine.py:77`) naming the components that produced it — the product's central trust claim.

### 3. Issue detection and resolution tracking
Negatives and elevated-priority records are grouped by `category::primary_topic`. Group size and mean severity set the issue's severity; groups of ten or more are marked `increasing`. Issue ids are a deterministic MD5 of `workspace:title` so the same complaint recurring in a later cohort merges into the existing row instead of duplicating — the resolution status is never reset by a subsequent upload (README lines 119-120, `upload.py:89-111`).

Operators move an issue Pending → In Progress → Resolved and record free-text `action_taken`. That ledger is the product's accountability artefact.

### 4. Recommendation generation
Every issue yields one recommendation drawn from a six-category action playbook (infrastructure, food, teaching, service, product, technical), carrying a supporting-evidence sentence that names the complaint count and category. Operators accept, reject, progress, or complete each one and attach notes.

### 5. Historical cohort comparison
Two cohorts are compared on positive rate, negative rate, complaint volume, and per-category counts. The engine returns a computed **trajectory verdict** — improving, declining, or stable — driven by two thresholds (positive sentiment shift > 5 pp *and* complaint drop > 10%). The headline demonstration claim is a **+51.5% positive shift and 93.1% complaint reduction** from September to November (README line 135).

### 6. Conversational intelligence assistant
A five-branch deterministic assistant: cohort comparison, most-common complaints, unresolved/critical status, per-category intelligence, and a default workspace summary. Each answer is computed from live records and returns cited source snippets. It is intentionally **not** a general-purpose LLM — no model is called; `.env.example` lines 18-20 state the LLM keys are reserved and unused.

### 7. Reporting and export
- **PDF** — a ReportLab document with an executive KPI table, the top eight issues with status, and the top four recommendations with evidence and expected impact.
- **CSV** — a raw record export including sentiment score, topics, and priority score.

### 8. Workspace tenancy and access model
Workspaces are the tenant unit; members hold Owner / Admin / Analyst / Viewer. The database enforces this with Row Level Security policies keyed on a membership helper. The application layer does **not** enforce it (see Code Quality Assessment).

## Users and Roles

| Role | Responsibility in the product |
|---|---|
| **Owner** | Creates the workspace, owns the plan, sees all analytics |
| **Admin** | Manages members and integrations, changes issue priority |
| **Analyst** | Uploads cohorts, works the issue and recommendation queues, asks the assistant |
| **Viewer** | Read-only audit access to reports |
| **Anonymous respondent** | Submits feedback through the widget or a public link without an account |

## Value Proposition as Implemented

The differentiation claimed is **transparency over black-box AI**: every sentiment score is a named lexicon compound, every category a countable keyword match, every priority a published formula, every recommendation a named playbook entry, and every assistant answer a computed metric with citations. A stakeholder can retrace any number on the dashboard to a rule in source.

That claim holds for the analysis pipeline. It does **not** hold for retrieval: the schema and the README advertise pgvector semantic search and a RAG assistant, but no code writes an embedding and the assistant matches substrings. The gap between advertised and implemented capability is the single most important business fact about this codebase (see Code Quality Assessment, and Architecture → Key Design Decisions).

## Business Rules Observed in Code

| ID | Rule | Evidence |
|---|---|---|
| BR1.1 | A feedback record is valid only if, after normalisation, it is ≥ 3 characters and contains at least one alphanumeric character | `preprocessing.py:27-37` |
| BR1.2 | Duplicate feedback is detected case-insensitively after normalisation, per batch | `preprocessing.py:40-59`, `file_processor.py:135-140` |
| BR1.3 | Sentiment is positive at compound ≥ +0.05, negative at ≤ −0.05, else neutral | `sentiment.py:62-67` |
| BR2.1 | A rating of 1–2 pushes a non-negative compound down by 0.4 (floor −0.8); 4–5 pushes a non-positive compound up by 0.4 (ceiling +0.8) | `sentiment.py:55-59` |
| BR3.1 | Priority = sentiment intensity (≤3.5) + severity keyword trigger (0 / 2.5 / 4.0) + frequency (0.5 / 1.5 / 2.5), capped at 10.0 | `priority_engine.py:31-65` |
| BR3.2 | Priority bands: ≥7.5 Critical, ≥5.0 High, ≥3.0 Medium, else Low | `priority_engine.py:68-75` |
| BR3.3 | Frequency contributes 2.5 at >20 reports, 1.5 at >5, else 0.5 | `priority_engine.py:55-62` |
| BR4.1 | Issues are formed only from negative records or records already at Critical/High/Medium priority | `issue_detection.py:14-17` |
| BR4.2 | Issue identity is `iss-<first 8 hex of md5("<workspace_id>:<title>")>` — stable across restarts and scoped per tenant | `issue_detection.py:67` |
| BR4.3 | An issue with ≥ 10 supporting records is marked `increasing`, otherwise `stable` | `issue_detection.py:77` |
| BR4.4 | Re-uploading a cohort must never reset an issue's resolution status (upsert with `ignore_duplicates`) | `upload.py:108-111` |
| BR5.1 | `.csv` is read UTF-8 and falls back to Latin-1 on decode failure; `.xlsx` uses openpyxl | `file_processor.py:76-85` |
| BR5.2 | A rating is accepted only if it parses to an integer in [1, 5]; otherwise it is dropped, not rejected | `file_processor.py:143-150` |
| BR6.1 | Trajectory is "improving" only when BOTH positive shift > 5.0 pp AND complaint drop > 10%; "declining" when shift < −5.0 pp; else "stable" | `historical_analysis.py:56-64` |
| BR7.1 | A workspace with zero matching records falls back to the full store rather than an empty result | `analysis.py:35-45`, `issues.py:44-46` |
| BR8.1 | Without Supabase credentials the service starts in "hybrid/local-resilient mode" and serves in-memory data | `database.py:16-17`, `DEPLOY.md:72-73` |

## Business Lifecycle

```
Onboard tenant → Ingest cohort → Analyse → Cluster issues → Recommend → Act → Compare cohorts → Report
```

Each arrow is a user-visible step backed by an endpoint. The loop closes on comparison: the product's promise is that a remediated issue shows up as a measured drop in the next cohort. The September → November demonstration exists entirely to prove that closure.

## Scope Boundaries

In scope and implemented: batch and single-record ingestion, NLP scoring, issue clustering and lifecycle, recommendation playbook, cohort comparison, deterministic assistant, PDF/CSV export, multi-workspace data model with database-level RLS.

Out of scope or stubbed: enforced authentication and authorisation, real LLM inference, vector embeddings and semantic retrieval, scheduled/recurring crawl, embedded-widget runtime, email or Slack notification, billing, audit-log export, and any automated test or deployment pipeline.
