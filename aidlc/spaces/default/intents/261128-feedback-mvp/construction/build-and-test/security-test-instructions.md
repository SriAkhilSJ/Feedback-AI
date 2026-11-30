# Security Test Instructions

The controls this product promises, and the test that would fail if one were removed.

| Control | Where it lives | Test | If it were deleted |
|---|---|---|---|
| A route refuses an unauthenticated caller | `resolve_session` on every authenticated route | `test_contract.py`, `test_reports_route.py` (`401`) | every route opens |
| A member cannot export or delete | `assert_role` at the route | U3's role matrix, `test_contract.py` | a member exports the workspace |
| A member's control is absent **and** refused | UI hides, API refuses | `Team.jsx` + the role tests | the button returns, and so does the data |
| A foreign row is 404, never 403 | `scope()` + `not_found` | `test_records_export.py` (equal body, equal call count) | the endpoint becomes a directory |
| The confirmation is the slug, and nothing echoes it | `?confirm=`, `field: confirmation` | `test_contract.py` (echo test) | a name pasted into the field is reflected |
| CSV formula neutralisation | `core/csv_safety.neutralise_for_export`, strings only | `test_records_export.py`, `test_reports_render.py` | `=SUM(A1)` executes in Excel |
| PDF markup escaping | `html.escape` at the `Paragraph` | `test_reports_render.py` (two hostile titles) | a theme title loses words or 500s |
| No record text in a report | the composer | `test_reports_compose.py`, `test_reports_render.py` | a customer's sentence leaves in a PDF |
| No personal data in a log line | the log vocabulary | `test_records_export.py`, `test_reports_route.py` | a log becomes a copy of the data |
| The token is not written by the client | `AuthContext`, the request interceptor | `apiClient.test.js` (`localStorage` is null) | a second place to leak it |
| No secret in the bundle | `VITE_` publishable values only | `check.ps1` + review of `frontend/.env` | a service-role key ships |
| The public door is closed by default | `allow_public_submissions`, migration 004 | `test_public_form.py` | anonymous writes to every workspace |
| The public route carries no session | its own axios instance, no interceptor | `PublicFeedbackForm.jsx` | a visitor's page sends a bearer |

## The three controls with no automated proof

| Control | Why | What closes it |
|---|---|---|
| The bundle contains no service-role key | a grep-style assertion is written but not in the gate | add `! grep -r "sb_secret\|service_role" dist/` to `check.ps1` |
| RLS is enforced when the publishable key is used | the API runs as service-role; RLS is the second fence, not the first | a test project with the publishable key and a policy set |
| A deleted workspace leaves nothing | the cascade is the database's | `pg_dump` before/after on a scratch database |

## What this product does not claim

- **It is not pen-tested.** The controls above are the ones the code enforces; a third-party
  assessment has not been run.
- **The report is not confidential after download.** It is a document for a manager; it carries
  themes and figures, never record text, and the person who downloads owns it.
- **Rate limiting is per network, not per person.** IPv6 is bucketed at /64 and IPv4 at /32; a
  shared office is one caller. That is stated in the deployment record, not hidden.
