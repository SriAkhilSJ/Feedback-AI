# Security Requirements — u1-walking-slice

**Stage:** NFR Requirements · **Unit:** U1 · **Date:** 2026-11-29
**Sources:** `inception/requirements-analysis/requirements.md` (NFR1, NFR2, NFR4), `functional-design/rules.md` (BR3, BR7, BR8), `inception/contract-design/contract-summary.md`

| ID | Requirement | Rule it enforces | Verification |
|---|---|---|---|
| NFR1.1 (SR-1) | Every workspace-scoped route validates the session server-side and answers 401 without one. The public submission route is the only exception. | BR7.1, BR7.4, NFR1 | contract test per route: no token → 401 |
| NFR2.1 (SR-2) | Every query and write is filtered by the caller's workspace, including lists, exports and aggregates. | BR7.3, NFR2, FR1.4 | two-workspace test: the second workspace's identifiers return nothing |
| NFR1.2 (SR-3) | Role checks run at the endpoint, not only in the UI: a member cannot run analysis or export records; an admin can invite, run and export but cannot delete; only the owner deletes. A member **may** download the report, because FR1.3 grants members report reads and only the records export is restricted. | BR7.2, FR1.3, FR6 | contract test per role per protected route → 403, plus a positive test that a member downloads the report |
| NFR4.1 (SR-4) | Personal data is masked before any text leaves the process: emails, phone numbers, @handles, runs of 7+ digits, and a detected customer name. | BR3.1–BR3.5, FR4.1 | unit tests over a fixture of each pattern |
| NFR4.2 (SR-5) | The analysis payload is the record's masked text and nothing else; submitter name, email, address and customer name never enter it. | BR3.7, FR3.3 | payload assertion in the intake test |
| NFR4.3 (SR-6) | Only the analysis component holds a provider credential; the key is read from the environment and never logged or returned. | BR3.6, NFR4 | static check of the settings surface and a log assertion |
| NFR4.4 (SR-7) | No personal data appears in logs, URLs or error bodies. | BR8.3, NFR4 | log and error-body assertions in the failure tests |
| SR-8 | The public rate limiter belongs to U2; this Unit provides the shared limiter utility and its store. | BR7.4, FR3.4 | N/A for this Unit's endpoint tests — U2 owns the route and its test |

## Threats considered

| Threat | Mitigation |
|---|---|
| Cross-tenant read through an unfiltered list | SR-2 plus a two-workspace test, not a code review |
| Session forgery | token validated against the identity provider on every request |
| Prompt injection through feedback text | masking plus a payload that carries text only; no instructions are taken from a record |
| Credential leak through logs | SR-6, SR-7 |
| Abuse of the one unauthenticated write | SR-8 |

## Deliberately deferred

- Full audit logging of every read: valuable, but not in this Unit and not required by the walkthrough.
- Encryption-at-rest configuration: provided by the managed database, not by this Unit's code.
