# Constraint Register

**Stage:** Feasibility & Constraints · **Date:** 2026-11-28 · **Scope:** `mvp`
**Upstream:** `ideation/intent-capture/intent-statement.md`

| ID | Type | Constraint | Source | Impact if violated | Status |
|---|---|---|---|---|---|
| C-01 | Technical | The delivery stack is the one already in the folder: Vite + React, FastAPI, PostgreSQL. Next.js / TypeScript / Tailwind is not a build target for this version. | intent statement, `Initial Scope Signal` | A rebuild would not fit the deadline | Fixed |
| C-02 | Technical | The AI client must speak the OpenAI-compatible interface so both Gemini and OpenAI work without code changes. | `feasibility-questions.md` Q1 | Vendor-specific code would block switching provider | Fixed |
| C-03 | Technical | Analysis calls must run server-side only; the provider key never reaches the browser. | Q1, Q2 | A leaked key is a cost and security incident | Fixed |
| C-04 | Technical | Both the CSV folder and the public form feed the same analysis path, so there is one ingestion contract, not two. | intent statement, `Success Metrics`; review feedback | Two paths double the verification work | Fixed |
| C-14 | Technical | v1 ingestion is a folder of CSV files plus one button that runs the work. No upload UI, drag-and-drop, or per-record flow is built for this version. | review feedback | Building an upload flow spends the window on work v1 does not need | Fixed |
| C-05 | Technical | No tests or CI baseline exists in the workspace; verification starts from zero. | workspace scan | Regressions cannot be detected automatically | Open |
| C-06 | Security | Personal data is masked before feedback text leaves the system, under a documented rule. The exact field list is not settled. | Q2 | Unmasked text leaves the boundary the person approved | Open |
| C-07 | Security | Workspace isolation must be enforced on every read and write: a business sees only its own feedback. | intent statement, `Initial Scope Signal` | Cross-tenant data leak | Open |
| C-08 | Regulatory | GDPR-grade handling is assumed until told otherwise, so deletion and export paths are in scope. | Q3 | Non-compliant handling of personal data | Assumed |
| C-09 | Delivery | The deadline is today; breadth of features is subordinate to a working walkthrough. | intent statement, `Initiative Trigger` | Scope creep costs the deadline | Fixed |
| C-10 | Delivery | Readiness is judged by the person alone, by running the walkthrough. No external sign-off applies. | intent statement, `Initiative Trigger` | Waiting on an unplanned reviewer wastes the window | Fixed |
| C-11 | Organisational | The model API key, the hosting account and available test data are unverified. | `feasibility-questions.md` Q4 | The first real call or first deploy is where the blocker surfaces | Open |
| C-12 | Product | CSAT and NPS are sentiment-derived proxies, not surveyed metrics, and must be labelled as such wherever shown. | intent statement, `Success Metrics` | The business reads a number it never measured | Fixed |
| C-13 | Product | No exclusions were named, so no feature may be dropped as "out of scope" without the person saying so; the walkthrough sequence is the only priority order. | intent statement, `Initial Scope Signal` | Silent scope loss | Fixed |
