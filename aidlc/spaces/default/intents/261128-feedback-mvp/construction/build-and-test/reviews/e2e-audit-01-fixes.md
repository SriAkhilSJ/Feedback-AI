# End-to-end audit: what was fixed, and how it was proven

Follows `e2e-audit-01.md` (2026-11-29). Every row below was re-checked against the
running SPA at `http://localhost:5173` and the API at `127.0.0.1:8000`, in Chromium,
not against the documents. Where a browser test covers the finding, the test is
named; `frontend/e2e/audit-fixes.spec.js` is that file.

**Result: 24 browser tests pass, 1 skipped (the signed-in walkthrough, which needs a
real account), `check.ps1` exits 0, frontend line coverage 82.44%, backend 94.72%.**

| # | Severity | Finding | What changed | Proof |
|---|---|---|---|---|
| C1 | Critical | `/dashboard/settings` blank for everyone — `currentWorkspace.name` read before the list arrived, uncaught, root unmounted | The page renders a "Loading your workspace…" state until the workspace exists, then the full page | `settings renders instead of blanking the page` |
| C2 | Critical | Switching workspace kept the old tenant's figures under the new name — nothing refetched | `WorkspaceContext` is now the single owner of the active workspace; the layout keys the screen on `currentWorkspace.id`, so a switch remounts and refetches | `switching workspace refetches under the new tenant` (asserts `X-Workspace-Id: ws-b` after the switch) |
| C3 | Critical | `/` laid out 560 px wide at 320 px, headline clipped, no way to scroll | Decorative blur blobs capped with `max-w-[130vw]`/`[100vw]`, hero stats grid stacks, `html, body { overflow-x: hidden }` | `the landing page does not scroll sideways at 320 px` (overflow ≤ 1 px) |
| M1 | Major | 13–77 px horizontal scroll on dashboard/feedback/team at 320 | `min-w-0` on the content column; windowed lists and panels can shrink | four `${route} does not scroll sideways at 320 px` tests |
| M2 | Major | 256 px dead gap between sidebar and content at ≥1024 | Removed the stale `lg:ml-64` (the sidebar is `lg:static`, so it is already in the flow) | `the sidebar and the content are adjacent at 1280 px` (gap ≤ 1 px) |
| M3 | Major | Mobile drawer stayed open after tapping a destination, covering it | The drawer closes on `location.pathname` change | covered by the 320 px route tests + `Team` nav test |
| M4 | Major | Landing advertised an assistant, cohort comparison and pgvector retrieval — none existed | Those claims removed; ingestion copy describes the folder upload and the public link that do exist | manual review of `/`, `proof/01-landing.png` |
| M5 | Major | The public feedback form had no in-app link anywhere | The reports screen prints `…/f/<slug>` from the session's workspace | `the public feedback link is shown, with the real slug` |
| M6 | Major | No completed run gave a bare 404 and an endless Retry | A 409 is shown as an instruction ("run an analysis first") with **no** Retry; other failures keep Retry | `a report with no run explains itself instead of looping a Retry` + unit test for the 409 |
| M7 | Major | A fresh account dead-ended on "Choose a workspace first. Retry" | The guard redirects to `/signin`, where the create-workspace step lives, once the membership read has finished for that person | `ProtectedRoute` reads `workspacesLoaded` (per-user id, not a boolean) |
| M8 | Major | Two divergent sign-in screens; the landing linked the legacy one | `Login.jsx` deleted; `/login` is a redirect to `/signin`; the landing links `/signin` | `/login is a redirect, not a second sign-in screen` |
| M9 | Major | Team screen unreachable from navigation | `Team` added to the sidebar | `the team screen is reachable from the navigation` |
| M10 | Major | "Save Changes" in Workspace General had no handler at all | The control answers: renaming is not available in this release, and it says so | manual + unit (`Settings` tests) |
| m1 | Minor | The "open it here" recovery link died 4 s after appearing | The blob URL is revoked when the panel unmounts or the next download replaces it, never on a timer | `ReportPanel` unit test + `regressions` download test |
| m2 | Minor | Sidebar said "Connected" and "v1.0.0" whatever the API said | Footer reads the same `/health` probe as the navbar and shows `v1.1.0` | `the sidebar footer repeats what /health answered` |
| m3 | Minor | "Data Ingestion" and "Live Preview" pointed at ids that did not exist | Both dead anchors removed | manual review of `/` |
| m4 | Minor | Unlabelled inputs, no `h1` on dashboard/team/reports | One `h1` per screen; the legacy screen that owned the unlabelled inputs is gone | `${route} has one h1`; `/login` redirect test |
| m5 | Minor | The folder picker was unreachable by keyboard (`display:none` input) | The input is `sr-only` with an `aria-label`, and the label shows `focus-within` | `the folder picker can be reached and opened from the keyboard` |
| m6 | Minor | Role badge said "OWNER" with no workspace | The badge renders only when a role exists | manual + member test |
| m7 | Minor | Members were offered owner-only write affordances | "Run Analysis", "Upload Datasets", the workspace "New" button and the invite form are shown only to the roles that can use them | `a member is not offered the write affordances` |
| m8 | Minor | Landing footer advertised "Developed for Lunetron Web Services Internship" | Removed; the registration placeholder example was also a real client name and is now neutral | manual review of `/` |

## What this audit did not cover

- The signed-in walkthrough against the live Supabase project, because it needs the
  account's password (test skipped, not passed).
- The eight backend SQL tests that need `SUPABASE_TEST_URL`.
- Render's free-instance cold start, which only appears on the deployed host.

The lesson from the run that produced the first report is now a project rule
(`aidlc/spaces/default/memory/project.md`, `## Mandated`): exercise the running
product in a browser before claiming anything is done, and treat a skipped browser
leg as NOT RUN.

## After the first production deploy (2026-11-29, same day)

The Vercel SPA is at `https://feedback-ai-omega.vercel.app` and was checked in
Chromium after the push: title `Feedback AI — customer feedback intelligence`,
`/login` redirects to `/signin`, no dead landing anchors, no internship line, no
page errors, and the widest element at 320 px ends at 320 px.

That check also caught a false pass in this suite: the 320 px tests measured
`document.scrollWidth`, which `overflow-x: hidden` pins to the viewport. They now
measure the widest element's right edge, and the hero (382 px), the glow blobs
(368 px), the stats grid and the analysis table (366 px) were fixed for real.

**Render is not current.** `https://feedback-ai-api-h13q.onrender.com` answers
`/health` 200 with `version: 1.0.0`, but `/api/dashboard`, `/api/reports/pdf` and
`/api/records/export` answer **404**, and `/api/workspaces` answers **200 without a
token**, returning seed data (`ws-enterprise-01`, "Lunetron Enterprise Workspace").
That is the pre-U2 demo backend, not this repository. The service needs a redeploy
from branch `main`, `rootDir: backend`, before the deployed product can be called
working. The Vercel environment is already pointed at it
(`VITE_API_BASE_URL=https://feedback-ai-api-h13q.onrender.com/api`).

### Resolved: the backend is on Render, current, and closed

A Render API key for `sriakhilsj123@gmail.com` did not own `feedback-ai-api-h13q`
(only three unrelated services were visible), so a new service was created in that
workspace from this repository:

- service: **feedback-ai-api** — `srv-dc6g9osipgvc73csbf8g`
- URL: `https://feedback-ai-api-c2na.onrender.com`
- deploy: commit **54882ed**, status `live`
- env: `ENVIRONMENT=production`, `ALLOWED_ORIGINS=https://feedback-ai-omega.vercel.app`,
  the Supabase keys, the LLM provider/base/model/key, `PUBLIC_RATE_LIMIT_SALT`,
  `TRUST_PROXY_HEADERS=1`, `PYTHON_VERSION=3.11.9`

Verified on the new host: `/health` 200 (`database_connected: true`,
`public_form.salt_configured: true`, `trust_proxy_configured: true`);
`/api/workspaces`, `/api/dashboard`, `/api/reports/pdf` and `/api/records/export`
all answer **401** without a token — the routes exist and nothing leaks.

Vercel production now carries `VITE_API_BASE_URL=https://feedback-ai-api-c2na.onrender.com/api`;
the deployed bundle contains that string, and a CORS preflight from
`https://feedback-ai-omega.vercel.app` answers 200 with
`access-control-allow-origin: https://feedback-ai-omega.vercel.app`.

**Still open, and it is not cosmetic:** the old service `feedback-ai-api-h13q`
is still reachable and answers `/api/workspaces` **200 without a token**,
returning seed data (`ws-enterprise-01`, "Lunetron Enterprise Workspace"). It is
not in the workspace this key can see, so it must be deleted or suspended from
whichever Render account owns it.
