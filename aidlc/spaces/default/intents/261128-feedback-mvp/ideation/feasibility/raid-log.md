# RAID Log

**Stage:** Feasibility & Constraints · **Date:** 2026-11-28 · **Scope:** `mvp`
**Upstream:** `ideation/intent-capture/intent-statement.md`

## Risks

| ID | Risk | Likelihood | Impact | Response | Owner |
|---|---|---|---|---|---|
| R-01 | The app has never been verified end to end by the person, so a break in the start-up or sign-in path consumes the window. | High | High | Run the walkthrough first, before adding anything, and fix what blocks it. | Person |
| R-02 | The AI provider key or credit is absent, so the first analysis call fails. | Medium | High | Check the key and one live call before wiring the UI to analysis. | Person |
| R-03 | CSAT and NPS are sentiment proxies and get read as surveyed metrics. | High | Medium | Label both as sentiment-derived wherever they are displayed. | Build |
| R-04 | Tenant isolation is asserted but unproven; one missing filter leaks another business's feedback. | Medium | High | Verify isolation with two workspaces before the walkthrough is claimed. | Build |
| R-05 | Masking rules are undefined, so personal data reaches the model. | Medium | High | Document the mask list, apply it centrally on the analysis call, and test one record. | Build |
| R-06 | Scope creep: the description names many features and nothing is excluded. | High | Medium | Order the work by the walkthrough sequence, not by feature appeal. | Person |
| R-07 | No tests or CI exist, so a fix breaks something else unnoticed. | High | Medium | Add a smoke test for the walkthrough path and run it after each change. | Build |

## Assumptions

| ID | Assumption | If it proves false |
|---|---|---|
| A-01 | The existing app starts and runs locally with the current configuration. | Time is lost to repair before any MVP work begins. |
| A-02 | An OpenAI-compatible key with credit is available for Gemini or OpenAI. | Analysis is stubbed and the walkthrough cannot complete. |
| A-03 | PostgreSQL is reachable from the API in the current setup. | Ingestion and analytics both stall. |
| A-04 | The person can supply or generate representative feedback for the walkthrough. | Verification runs on synthetic data only. |
| A-05 | GDPR-grade deletion and export can be met with straightforward delete-by-workspace and export-to-CSV paths. | A larger compliance design is needed than the deadline allows. |

## Issues

| ID | Issue | Status |
|---|---|---|
| I-01 | No automated tests or CI baseline exists. | Open |
| I-02 | The personal-data mask rule is not written down. | Open |
| I-03 | The provider key, hosting account and test data are unverified. | Open |

## Dependencies

| ID | Dependency | Needed by | Owner |
|---|---|---|---|
| D-01 | Working PostgreSQL instance reachable from the API. | Ingestion | Person |
| D-02 | OpenAI-compatible API key with credit. | Analysis | Person |
| D-03 | A folder of representative CSV files to run the v1 button against. | Walkthrough | Person |
| D-04 | A running local environment for the walkthrough. | Verification | Build |
