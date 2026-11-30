# Intent Backlog

**Stage:** Scope Definition & Prioritization · **Date:** 2026-11-28 · **Scope:** `mvp`
**Upstream:** `ideation/intent-capture/intent-statement.md`, `ideation/feasibility/feasibility-assessment.md`, `ideation/feasibility/constraint-register.md`

Ranking uses MoSCoW, with the dependency order from `scope-definition-questions.md` Q1 A fixing the sequence. Every item is **Must** because nothing may ship thin; the order below is the build order, not a priority difference.

| # | Backlog item | Capability | Depends on | Must / Should | Value it proves |
|---|---|---|---|---|---|
| IB-01 | Tenant boundary and feedback record | Workspaces | — | Must | A business's data is separable from another's |
| IB-02 | Sign-up, sign-in, workspace creation | Authentication | IB-01 | Must | An owner can own a workspace |
| IB-03 | Invite team members with admin and member roles | Authentication | IB-02 | Must | More than one person works in one workspace |
| IB-04 | CSV folder reader and the run button | Ingestion | IB-01 | Must | The app turns a folder of feedback into records |
| IB-05 | Public feedback form and its submit path | Ingestion | IB-01 | Must | Feedback arrives without a CSV |
| IB-06 | Personal-data masking on the analysis call | Analysis | IB-04 | Must | Nothing unmasked leaves the system |
| IB-07 | OpenAI-compatible client (Gemini and OpenAI) | Analysis | IB-06 | Must | The analysis works against either provider |
| IB-08 | Sentiment and category analysis | Analysis | IB-07 | Must | Each record gets a sentiment and a category |
| IB-09 | Recurring complaints and emerging trends | Analysis | IB-08 | Must | Themes are grouped and change is visible |
| IB-10 | Improvement recommendations | Analysis | IB-09 | Must | The analysis suggests what to do next |
| IB-11 | Top-good and top-bad views, ranked | Dashboard | IB-08 | Must | The central promise: what customers loved and hated most |
| IB-12 | CSAT, NPS and sentiment-derived satisfaction score | Dashboard | IB-08 | Must | Satisfaction is visible and labelled as sentiment-derived |
| IB-13 | Downloadable report | Reports | IB-11, IB-12 | Must | The analysis leaves the product in a usable form |

## Ordering rationale

1. The tenant boundary comes first because every later query depends on it; a leak found after the dashboard is built costs more to fix (`constraint-register.md` C-07).
2. Ingestion precedes analysis because the analysis needs real records to run against.
3. Masking precedes the provider call so the privacy constraint is never bypassed "temporarily" (`constraint-register.md` C-06).
4. Dashboard follows analysis because the views are projections of analysis output, not separate logic.
5. Reports come last because they read both the views and the metrics.

## Carried risk

All thirteen items are Must against a same-day deadline. If any single item fails, the walkthrough fails with it. The feasibility RAID log already names the three checks that most likely break the chain: provider key and credit, clean application start-up, and tenant isolation.
