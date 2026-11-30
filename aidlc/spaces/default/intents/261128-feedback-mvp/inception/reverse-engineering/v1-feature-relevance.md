# v1 Feature Relevance

**Stage:** Reverse Engineering · **Date:** 2026-11-28 · **Scope:** `mvp`
**Basis:** `aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/` (the scan), `ideation/scope-definition/scope-document.md`, `ideation/scope-definition/intent-backlog.md`

This note answers the question asked at the gate: which of the features the scan found are needed for v1, and which are not. The nine Code KB artifacts stand as the scan wrote them; this note is the decision layer on top of them.

## Needed for v1 — keep and build on

| Feature the scan found | Component | Why v1 needs it |
|---|---|---|
| CSV/Excel ingestion with column detection, validation, deduplication | Dataset Ingestion Pipeline (`file_processor.py`, `preprocessing.py`) | The folder upload and Run analysis button drive exactly this path |
| Sentiment, ten-category classification, key phrases, priority score | NLP Analysis Services | Sentiment, categories and issue priority are all Must capabilities |
| Negative clustering with a stable `md5(workspace:title)` identity and Pending → In Progress → Resolved | Issue Detection & Resolution Module | Recurring complaints and issue prioritisation |
| One grounded action per issue from the category playbook | Recommendation Engine | Recommendations are a Must capability |
| Cohort-over-cohort comparison and trajectory verdict | Historical Trend Analyzer | Emerging trends are a Must capability |
| PDF executive report and CSV export | Report Generation Module | Downloadable reports are a Must capability |
| Schema, workspace membership and RLS policies | Supabase Persistence Layer | The multi-tenant boundary the person approved |

**Two gaps, not features:** nothing in the code calls a language model, and no endpoint validates a session. Both are new build work for v1, recorded in `constraint-register.md` C-06 and C-07 and in the intent backlog (IB-06 to IB-10).

## Not needed for v1 — do not carry forward

| Feature the scan found | Component | Why it is out |
|---|---|---|
| Chatbot question answering (five keyword handlers, a hardcoded `similarity: 0.92`, a non-derived Wi-Fi claim) | Chatbot Assistant Service, chat page | Not in the walkthrough; it answers none of the six Must capabilities |
| URL crawler, inbound webhook, integrations page | Web Integration Module | The public feedback form is needed; crawling and webhooks are separate intake channels never asked for. The webhook also accepts any API key |
| Marketing landing page and 3D hero (three.js, react-three-fiber) | Frontend SPA | Presentation only; the walkthrough starts at sign-in |
| Seeding three demonstration cohorts at import (~142 records) | In-Memory Data Store | It makes the process-local lists a second source of truth and hides a broken database |
| `embedding` column and `match_feedback_records` RPC | Supabase Persistence Layer | No writer exists, so the retrieval they advertise never runs |
| `chatbot_conversations`, `chatbot_messages`, `analysis_jobs` tables | Supabase Persistence Layer | No writer exists |
| Sample load and clear endpoints | Dataset Ingestion Pipeline | Development conveniences, not part of the walkthrough |

## What this means for downstream stages

- Do not design against retrieval-augmented generation: the schema has the column and the function, but no code writes embeddings and the chatbot performs no similarity search.
- Do not treat the in-memory lists as the store of record. Supabase is the store of record; the lists are demo scaffolding to remove.
- Keep the four things the scan rated as genuinely good: the priority algorithm, the deterministic issue identity, the RLS policy set, and the offline-degradation mode.
