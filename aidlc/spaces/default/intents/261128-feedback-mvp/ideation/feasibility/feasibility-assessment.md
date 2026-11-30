# Feasibility Assessment

**Stage:** Feasibility & Constraints · **Date:** 2026-11-28 · **Scope:** `mvp`
**Upstream:** `ideation/intent-capture/intent-statement.md`

## Verdict

**Feasible for a same-day MVP, with three checks that must pass before the walkthrough can be claimed.**

The work extends an application that already runs in this folder — a Vite + React frontend, a FastAPI API and PostgreSQL ([intent-statement.md](../../intent-capture/intent-statement.md), `Initial Scope Signal`). Every capability the walkthrough needs (CSV upload, dashboard, public form, reports) has a home in that existing structure, so the work is hardening and completing rather than building a new system.

## Technical viability by capability

| Capability | What exists | What is missing | Verdict |
|---|---|---|---|
| Authentication and workspaces | Accounts and roles are part of the answer set (owner, admin, member) | Role enforcement must be verified tenant by tenant | Feasible |
| CSV ingestion — v1 is a folder of CSV files | An ingestion path exists in the backend | Reading every CSV in that folder and running the parse-to-analysis path, with error reporting per file | Feasible |
| Public feedback form | A frontend route pattern exists | A public, unauthenticated submit endpoint scoped to a workspace | Feasible, needs a new endpoint |
| AI analysis (sentiment, categories, complaints, trends, recommendations) | A provider abstraction is reachable | A single OpenAI-compatible client that also works for Gemini | Feasible; provider-agnostic by design |
| Analytics and satisfaction metrics | A dashboard surface exists | CSAT, NPS and a sentiment-derived score computed as sentiment proxies | Feasible, definition risk noted |
| Downloadable reports | Report surfaces exist | Export path that runs inside the walkthrough | Feasible |

## Risk analysis

1. **The application has never been verified end to end by the person.** A friend's report is the only current evidence that it runs (intent statement, assumptions). This is the largest risk: a hidden break in the start-up path would consume the whole remaining window.
2. **The AI provider is not yet exercised.** An OpenAI-compatible client covers Gemini and OpenAI, but neither key has been confirmed to exist or hold credit; the first call is the real test.
3. **CSAT and NPS are sentiment proxies, not surveyed metrics.** The dashboard will print numbers the business never measured unless the label and the derivation are shown together. This is a definition risk, not a technical one.
4. **Tenant isolation is asserted but unproven.** With one business per workspace and role-based membership, a missing filter in any query is a data-leak risk, so isolation needs an explicit check rather than an assumption.
5. **No tests or CI baseline exist in the workspace.** Verification therefore starts from zero, which is why the walkthrough is the primary evidence for this deadline.

## Constraints that shape the build

- **Ingestion for v1 is a folder of CSV files plus one button that runs the work.** There is no per-record upload flow to build: the app reads the folder when the button is pressed, and the button is the whole v1 user action.
- The existing stack is the delivery stack; the Next.js / TypeScript list is aspirational and out of scope for this version (intent statement, `Initial Scope Signal`).
- The deadline is today, so the walkthrough outranks breadth of features.
- Feedback reaches an external model only after personal data is masked, so the masking step sits on the critical path of every analysis call.
- GDPR-grade handling is assumed, so deletion and export paths are in scope even though no user has yet asked for one.

## What must be true before "done" can be claimed

1. The app starts, signs in, and creates a workspace without an error.
2. The CSV folder is read when the run button is pressed, and both a top-good and a top-bad view render from it.
3. A visitor submits the public form and the submission appears in the dashboard.
4. Recommendations render and are judged useful by the person.
5. A report downloads.
6. No step of that sequence stops with a visible error.

If any of the three checks (provider key and credit, application start-up, tenant isolation) fails, it is a constraint on the plan rather than a reason to abandon the MVP.
