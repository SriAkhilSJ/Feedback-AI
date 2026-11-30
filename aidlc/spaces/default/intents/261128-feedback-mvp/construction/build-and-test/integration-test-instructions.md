# Integration Test Instructions

The boundaries between Units, and the command that proves each one. Every test here runs in the
existing suites; nothing new is needed to execute them.

| Boundary | What could break | Test | Command |
|---|---|---|---|
| U1 → database | a read crossing tenants | `test_scope.py`, `test_contract.py` | `pytest backend/tests` |
| U1 → provider | a request carrying personal data | `test_masking.py`, `test_analysis.py` | same |
| U2 → U1 (public record) | a submission landing in the wrong workspace | `test_public_form.py` | same |
| U2 → SQL functions | the rate limit admitting over budget | `test_public_sql.py` | **needs `SUPABASE_TEST_URL`** |
| U3 → U1 (roles) | a hidden control that the API allows | `test_members.py` + U3's matrix | `pytest backend/tests` |
| U3 → U4 (export ≠ report) | two documents claiming the same name | `test_records_export.py`, `test_reports_route.py` | same |
| U4 → U1 (C7 payload) | the report reading a field the read does not return | `test_reports_route.py`, `test_dashboard_fields.py` | same |
| U4 → reportlab | a customer title as markup | `test_reports_render.py` | same |
| U5 → API (shape) | a screen reading `response.data` from an unwrapped payload | `apiClient.test.js` | `npm --prefix frontend run test` |
| U5 → U1 (states) | a spinner over stale figures during a run | `screenState.test.js`, `DashboardNext`'s poll | same |
| U5 → U4 (download) | a client-composed filename | `ReportPanel.test.jsx` | same |

## The four boundaries with no automated proof, and what would close each

| Boundary | Why it is unproven | What closes it |
|---|---|---|
| API ↔ Supabase, at volume | no scratch database | `SUPABASE_TEST_URL` and the 8 skipped tests |
| API ↔ clock, cold start | no sleeping instance in CI | a deploy preview with a 20-minute idle window |
| SPA ↔ browser, at 320 px | no Playwright browser installed | `npx playwright install chromium` and `E2E_BASE_URL` |
| SPA ↔ API, the whole walkthrough | same | the same, with a real account |

## The manual walkthrough, in order

1. Sign in. 2. Choose a folder with two CSV files. 3. Press Run analysis. 4. **While it runs, confirm
no figure from the previous run is on screen.** 5. Read the dashboard: six sections, the
sentiment-derived labels. 6. Download the PDF and the CSV; open both. 7. As a member, confirm the
export and delete controls are absent. 8. Delete the workspace as the owner, typing the slug.

A deployment is done when this passes, not when the deploy command returns.
