# Code Summary — u5-web-client

**Built:** the web client's session handling, one API client, five primitives, the dashboard with
the live-run rule, the team screen, the report panel, and **the test runner the frontend never
had**. **Frontend suite:** 49 tests, 98% lines on the modules this Unit owns. **Backend:** 312
tests unchanged. `check.ps1` exit 0.

## What changed for a person using the product

| Before | Now |
|---|---|
| a demo `demo_user` appeared when Supabase was not configured | the sign-in screen, honestly unable to sign in |
| the token was copied into `localStorage` under `supabase_auth_token` | the Supabase session is the only holder |
| a run streaming left the previous run's figures on screen | the panels are replaced by progress, per your rule (BR12.14) |
| no screen had a named error state | every screen says `<action> failed (<status>). Try again.` with a Retry |
| the entry bundle carried `three`/`drei` (≈392 KB gzip) | **164 KB** entry, the 3D scene in its own lazy chunk |
| no frontend tests at all (`A-11`) | **49 tests**, gated at 80% lines in `check.ps1` |

## The pieces

| Module | Owns |
|---|---|
| `lib/screenState.js` | the five states, `running` first |
| `hooks/useResource.js` | one fetch, one state, one Retry |
| `services/api.js` | the only network path: bearer from the session, 30 s / 60 s timeouts, one error shape, the server's filename |
| `components/StateBlock` | exactly one state marker per render |
| `components/WindowedList` | every item in the array, ≤ ~50 rows in the DOM |
| `components/ErrorBoundary` | a contained crash |
| `components/ReportPanel` | preparing → downloading → done → failed |
| `pages/DashboardNext.jsx` | the run bar, the three figures, the windowed lists, and no stale data |
| `pages/Team.jsx` | own row, role/removal when rows exist, owner-only delete with the typed slug |

## Verified by running it

| Claim | Evidence |
|---|---|
| The entry no longer carries the 3D scene | `npm run build`: `index` 574 KB raw / **164 KiB gzip**; `landing-vendor` 244.7 KiB separate; `Landing` 3.9 KiB lazy |
| The budget is a gate, not a warning | `check-bundle.mjs` fails the build over 200 KiB on `index`; `check.ps1` runs it |
| The frontend contributes to the floor | `vitest --coverage`: **98.04% lines**, 90.3% branches on the owned modules, thresholds 80/75 enforced |
| A crash does not take the page | a test throws inside the boundary and asserts the message plus Reload |
| The token is not written by this code | a test asserts `localStorage.supabase_auth_token` is null after the request interceptor runs |

## What the first review found, and what was fixed in response

The review returned five Criticals, all from replacing the session and API layer without
updating what consumed it. Fixed here:

| Finding | Fix |
|---|---|
| The client unwrapped responses while three screens read `.data` | the client returns the axios shape its consumers expect; the new screens unwrap once at their call site |
| Five nav links and the landing's sign-in bounced to the landing | the route tree is restored (`upload`, `integrations`, `analysis`, `feedback`, `reports`, `team`, `settings`) |
| "Run analysis" faked a run id and polled a 404 | the dashboard reads `active_run_id`, the key the upload screen writes, and clears it when the run terminates |
| The poll compared against a state the API never returns | it now stops on `completed`, `failed` or `completed_no_usable_records` |
| The public form was unrouted | `/f/:slug` renders it with its own axios instance: no shell, no bearer, no tenant header |

Also added: `playwright.config.js` and `e2e/walkthrough.spec.js` — the walkthrough, the 320 px
check and the keyboard check, skipped unless `E2E_BASE_URL`, `E2E_EMAIL` and `E2E_PASSWORD` are
set, because a walkthrough with invented credentials proves nothing.

## Not done, and named

- **The walkthrough has not been run.** The spec exists and the package is installed, but no
  Playwright browser binaries are installed here and no deployment credentials were supplied, so
  the accessibility and 320 px claims remain unverified.
- **Function coverage is 77.5%** (gated at 75) while lines are 98%: the API client's interceptor
  callbacks inflate the function count.
- **The repository-wide 80% floor is still unmet** — the legacy screens have no tests. This Unit
  moves it from "impossible" to "measured and improving", which is the honest claim.
