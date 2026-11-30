# Cross-Unit Traceability

Every requirement the intent took on, and the Unit that owns it — with the state of its evidence.
The IDs are the ones `inception/requirements-analysis/requirements.md` defines; nothing is
renamed here.

## Functional requirements

| Requirement | Owner | Evidence | State |
|---|---|---|---|
| FR1.1 sign in | U1 | `test_contract.py`, `pages/SignIn.jsx` | built |
| FR1.2 create a workspace | U1 | `test_contract.py` (the atomic function), `create_workspace_with_owner` | built, applied live |
| FR1.3 invite and roles | U3 + U5 | the role matrix built and tested; **the invite is out of v1** by the person's decision | partial, by decision |
| FR1.4 tenants apart | U1, U3 | `test_scope.py`, the recording-double tests in `test_records_export.py` | built |
| FR2.1–FR2.7 folder, parse, dedupe, run | U1 | `test_intake.py`, `test_runs.py` | built |
| FR3.1–FR3.5 the public form | U2 | `test_public_form.py`, applied to the live project | built |
| FR4.1–FR4.7 analysis, themes, trends | U1 | `test_analysis.py`, `test_themes.py`, `test_runs.py` | built |
| FR5.1–FR5.4 dashboard and states | U1 + U5 | `test_contract.py`, `screenState.test.js`, `StateBlock.test.jsx` | built |
| FR6.1–FR6.3 the report | U4 | `test_reports_*`, a real 68 KB PDF from live data | built |
| FR7.1 export | U3 | `test_records_export.py`, a real 28-row export from live data | built |
| FR7.2 delete | U3 | `test_contract.py`, migration 006's cascade indexes applied | built |
| FR8.1–FR8.2 health and failures | U1 | `main.py`'s health check, `test_contract.py` | built |

## Non-functional requirements

| Requirement | Owner | Evidence | State |
|---|---|---|---|
| NFR1/NFR2 auth and tenancy on every route | all | `test_contract.py`, the scoped-read tests | built |
| NFR3 latency | U1, U4, U5 | PR-7's budget; the p95 targets are **deferred** (no timing harness) | deferred, named |
| NFR4 no personal data in logs | all | `test_records_export.py`, `test_reports_route.py` | built |
| NFR5 accessibility | U5 | the per-component obligations in `frontend-components.md`; axe is installed, **not run** | specified, unverified |
| NFR6 failures visible | all | the error envelope, `ErrorBoundary`, the `[report]`/`[export]` lines | built |
| NFR7/NFR8 maintainability, responsive | U5 | the 80/75 coverage gate; the 320 px spec exists, **not run** | partial |
| NFR9 `/health` proves something | U1 | `database_connected` from a real query | built |
| NFR10.x the public form | U2 | the U2 traceability; NFR10.6 **unproven** | partial |
| NFR11.x team, export, delete | U3 | the U3 traceability; the volume claims **unproven** | partial |
| NFR12.x the report | U4 | the U4 traceability; p95 and text extraction **unproven** | partial |
| NFR13.x the client | U5 | the U5 traceability; the walkthrough **unrun** | partial |

## The honest summary

- **Every functional requirement is built**, except FR1.3's invite, which the person removed from
  v1 deliberately and which the record marks partial rather than delivered.
- **Every measurable NFR has a test or a named reason it does not**, and the four categories that
  do not are all environment-bound: a test database, a deployed timing harness, a browser binary,
  and a manual accessibility pass.
- **The 80% whole-repository floor** is met by the backend (94.72%) and by the frontend modules this
  intent wrote (98%); it is **not** met across the legacy frontend, which has no tests. That is the
  one number in this document that is not where the team asked it to be, and it is written here
  rather than omitted.
