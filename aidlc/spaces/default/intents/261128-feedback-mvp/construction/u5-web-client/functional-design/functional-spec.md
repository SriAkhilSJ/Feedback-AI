# Functional Specification — u5-web-client

**Upstream:** `inception/units-generation/unit-of-work.md` (U5 and the absorption note), `inception/user-stories/stories.md` (every UI criterion and the five states), `inception/requirements-analysis/requirements.md` (FR1, FR3, FR5, FR6, FR7, NFR3–NFR8), `inception/refined-mockups/` (`mockups.md`, `interaction-spec.md`, `design-system-mapping.md`, `accessibility-checklist.md`), `inception/contract-design/contract-summary.md` (C1, C3, C4, C9), `construction/u1-walking-slice/functional-design/`, `construction/u2-public-form/functional-design/` (including D4), `construction/u3-team-and-data/functional-design/` (the no-invite decision of 2026-11-29), and the current `frontend/src`.

One shell, six surfaces, one document. This Unit owns what the person sees, and it
owns nothing the backend already decides. The specification is therefore mostly
about three things the backend cannot hold: **which state is on screen**, **what a
refusal leaves behind**, and **the order a keyboard and a screen reader meet the
page in**.

## Scope

| In | Out |
|---|---|
| Six routed surfaces and the global shell | Any business rule the API also enforces (BR12.8) |
| The five states on every surface, with their copy | A settings surface — no contracted route reads or writes workspace settings (D5) |
| Role projection and the hidden controls | The role matrix itself — U3's BR10 owns it |
| The public page's markup and its privacy sentence | The public submission, its validation and its rate limit — U2's |
| Blob downloads for the report and the two CSVs | Composing the report or the CSV — U4's and U3's |
| Absorbing, rewriting or retiring the existing screens | A second design language, a chart library, or any new dependency |
| The 320–1440 px layout and the WCAG 2.1 AA conventions | The contrast measurement evidence, recorded at Build and Test (BR12.20) |

## Route map

| Route | Surface | Guard | Requests | In the primary nav |
|---|---|---|---|---|
| `/signin` | S1 Sign in and create an account | anonymous (a signed-in visitor is sent on) | Supabase Auth client, `GET /workspaces` | no |
| `/workspace/new` | S2 Create a workspace | authenticated | `POST /workspaces` | no |
| `/dashboard` | S3 Dashboard | workspace | `GET /dashboard`, `POST /feedback/run`, `GET /feedback/runs/{runId}`, `GET /reports/{format}` | yes |
| `/feedback` | S4 Feedback | workspace | `GET /dashboard`, `GET /feedback`, `POST /feedback/run`, `GET /feedback/runs/{runId}`, `GET /records/export` | yes |
| `/team` | S5 Team | workspace | `GET /workspaces`, `DELETE /workspaces/{id}/members/me` (leave), `DELETE /workspaces/{id}` (delete) | yes |
| `/f/:slug` | S6 Public feedback form | none (unauthenticated by design) | `POST /public/{slug}/feedback` | no |
| — | S7 Report | not a surface | `GET /reports/pdf`, `GET /reports/csv` | no |

Redirects, kept so an old link is not a dead end: `/` → `/dashboard` when a
workspace resolved, else `/signin`; `/dashboard/upload` and `/dashboard/analysis` →
`/feedback`; `/login` and `/register` → `/signin`; any other path → the shell's
"Page not found" state with a link back to the dashboard, never a redirect to `/`.

**S7 is a document, not a page.** Its entry points are two controls in the
recommendations panel header on S3 — "Download PDF" and "Download CSV" — available
to every role (FR1.3; C4 permits every member role to read reports). The per-record
export is a different file and lives on S4 as "Export records CSV", visible to owner
and admin only (BR10.6). Keeping the two CSVs on different screens is deliberate:
they answer different questions and their names now say which is which.

## Screen inventory and the five states

Every surface renders exactly one `ScreenState` (BR12.3). Form surfaces (S1, S2,
S6) have no fetched data, so their five names map onto the form's own states, and
the mapping is stated per screen rather than left implied.

| Surface | loading | empty | populated | error | partial |
|---|---|---|---|---|---|
| **S1** Sign in | submit pressed, button shows "Signing in…" and is disabled | first paint — the form is the content | fields filled and valid, submit enabled | field error under the field, or one form-level sentence; typed values kept | one field invalid, the other valid — only the invalid one is marked |
| **S2** Create workspace | submit pressed, "Creating…" | first paint, name empty, Owner role shown as fixed | valid name, submit enabled | the API's field sentence for `name`, or the form sentence | name valid, description empty (allowed) — not an error |
| **S3** Dashboard | shell plus panel skeletons, first entry with no previous run | no completed run — "Nothing analysed yet" and the Choose folder control | metrics, both views, recommendations, trends, run summary | the failed request's sentence plus one Retry; no figures replaced | one view empty while the other renders; or a first run with nothing to compare |
| **S4** Feedback | skeleton run bar, skeleton table | no records — the Choose folder control and the public link | run bar, per-file results, records page, public submissions, export control | the failed request's sentence plus Retry; the rows already loaded stay | some files unreadable or partial; some records "not analysed yet"; either is labelled |
| **S5** Team | skeleton member row | the caller is the only member — stated, with the no-invite sentence | the caller's row and any row a list route returns, with controls where they apply | the workspace request's sentence with Retry; or one row's change refused inline with the row kept | a role change refused on one row while the rest loaded |
| **S6** Public form | submit pressed, "Sending…" | first paint — title, three fields, privacy sentence | message typed, submit enabled | field error with the text kept; or "This link is not active." naming nothing | rate-limited — the form keeps its text and states the wait |

Two shell states sit above all six and are not surfaces of their own: **bootstrapping**
(shell skeleton, BR12.23) and **no workspace** (authenticated, zero workspaces — S2's
sentence and its form, reached by redirect). A 401 is not a state: it is BR12.24's
single trip to S1.

## S1 — Sign in and create an account (`/signin`)

- One page, two modes: sign in, and "New here? Create an account". Mode is a prop,
  not a route — signing up and signing in end in the same place.
- Fields: email, password, with labels above and errors below (mockups S1). Submit
  is disabled only while submitting; it is never disabled for being empty, because a
  disabled button with no explanation is the pattern this stage rejects.
- On success: `GET /workspaces`. Non-empty → `/dashboard`. Empty → `/workspace/new`.
- Field-level errors come from the API's `detail.field` when present; the existing
  message-alias table is kept only as a fallback for Supabase's own wording.
- **Empty/populated/partial** are the form's, per the table above. There is no
  loading skeleton because there is no data to shape.

## S2 — Create a workspace (`/workspace/new`)

- One required field (name), the fixed Owner role shown as a value rather than a
  control, and one sentence that the creator becomes the owner.
- Reachable three ways: after signing up with no workspace, from the no-workspace
  redirect, and from the account menu ("New workspace"). A route rather than a step
  inside S1, because a person with a session and no workspace must be able to reach
  it directly, and a step inside another screen cannot be linked to.
- On 201: the workspace is added to `SessionBoot.workspaces`, selected, and the
  person lands on `/dashboard`.

## S3 — Dashboard (`/dashboard`)

Renders `GET /dashboard` only (BR12.11), in this order: run bar, metric row, two
theme panels side by side, recommendations panel (with the two download controls in
its header), trends panel, run summary line.

- **Run bar:** folder summary, `Choose folder` (opens the folder dialog), `Run
  analysis` (disabled until a CSV is found; not rendered for a member), status text.
  Its `aria-live="polite"` output comes from the shell's region, not a second one.
- **Metric row:** CSAT, NPS, Sentiment score; each figure carries "sentiment-derived"
  adjacent to it (FR5.1, BR6.1–BR6.3). A null figure renders "n/a" with its reason,
  never "0%".
- **Both views:** same heading level, same width, neither collapsed (BR5.9). Each
  row is `rank · theme · category chip · mentions`; the chip carries the word.
- **Live run:** while a run is streaming, **no result from the previous run is shown**.
  The panels are replaced by the run's progress (stage, files read, records analysed)
  and the sentence that says a new run is in progress, so nobody reads the last run's
  figures as this run's. This is the person's own rule, stated during U3: *"until the
  streaming ends, I don't want to see the output"* (BR12.14). When the stream ends, the
  panels return with the run that just completed.
- **First run:** the trends panel says there is nothing to compare yet; that is the
  `partial` state, not an error.
- **Empty:** "Nothing analysed yet", the API's `message` when present, and a Choose
  folder control. For a member the control is replaced by "An owner or admin starts
  the analysis." (BR12.4).

## S4 — Feedback (`/feedback`)

Three blocks on one surface, in this order: run bar and per-file results; public
submissions; records.

- **Run bar:** identical to S3's, same component. Per-file results render
  `files[]` — name, outcome as a word (`OK`, `partial · n skipped · m duplicates`,
  `failed`), so a partial run is never presented as complete (BR1.12).
- **Public submissions:** the records on the page in hand whose `source` is `public`, newest first as the API orders them, each with its time, message and sentiment word. The block is labelled "From this page" and its zero state reads "No public submissions on this page yet — the public link is above." It never claims a workspace-wide count, because the contract gives it none; a record with no sentiment says "not analysed yet" rather than being hidden.
- **Public link:** the workspace's `slug` from `GET /workspaces`, shown as
  `<origin>/f/<slug>` with a copy control and one caveat sentence — the page
  answers "This link is not active." until the workspace's public door is opened
  (D5). No toggle is rendered, because no route reads or writes that setting.
- **Records:** `GET /feedback?page=n&size=50`; the search box and the two selects say
  "this page" and filter the returned rows only (BR12.12). The table keeps native
  semantics; below 768 px it scrolls inside a labelled, focusable region rather than
  restacking, because five columns lose their meaning when stacked (BR12.22, and the
  one deviation from `mockups.md`'s "tables become stacked rows", stated here).
- **Export records CSV:** owner and admin only (BR12.10), a blob download
  (BR12.16), labelled distinctly from the report's CSV. It sits here because U3's
  WF7 has the person press Export on the feedback screen; the same control also
  appears in S5's workspace-data section, backed by the same component and route.
- Deletion is not offered here. It belongs to S5's workspace-data section, where the
  person is already looking at the workspace rather than at their customers' words.

## S5 — Team (`/team`)

- **The member rows this surface can actually show.** C3 defines invite, role change
  and removal, but **no member-list route**, and `GET /workspaces` returns the
  caller's own membership and not the others'. So S5 renders the caller's own row —
  name, email and role from the session and `GET /workspaces` — and no other row.
  In a v1 workspace that is complete rather than thin: a workspace has exactly one
  membership (U3), so "you are the only member" is the truth, and the screen says it.
  Recorded as D10.
- Role change and removal controls are specified — a select on a non-owner row, a
  Remove confirmation naming the person, the row kept on failure — and are rendered
  for any row the API returns. With D10 open, that is no row in v1, so they are built
  and tested rather than exercised. The design does not invent a list route to make
  them appear: BR12.1 forbids a surface calling a route no contract names, and a
  fabricated member row would be the demo-data failure this intent has been removing.
- **Leave workspace** for admin and member, through `DELETE /workspaces/{id}/members/me` — U3 routes `me` to its own leave handler, and a member's delete of another id is refused `403`. Never offered to the owner.
- **No invite form** (BR12.29). U3 deferred invitations on 2026-11-29, so no
  contracted route creates a member; the screen says once that invitations are not in
  this release and explains that roles and removal apply to people already in the
  workspace. AC1.2.1 and AC1.2.2 are unreachable in v1 and are recorded as such (D6).
- **Workspace data:** Export records CSV (owner, admin) and Delete workspace (owner),
  each with the sentence that says what it does.

## S6 — Public feedback form (`/f/:slug`)

Bare surface: no shell, no navigation, no account menu. One centred column, 640 px
maximum.

- Title: the workspace's display name. Fields in tab order: message, name, email,
  then the single primary button.
- Labels: "Your feedback" (required), "Your name (optional)", "Email (optional)".
- **The privacy sentence, owned here** (BR12.26): *"Your name and email are
  optional. They are stored with your message and are never sent for analysis."* It
  sits under the email field, above the button, is referenced by the form's
  `aria-describedby`, and each optional label also says "optional" — the sentence is
  not a footnote. This is AC3.2.1, and U2 stores nothing that would contradict it
  (BR9.3).
- On 201: the form clears and an acknowledgement renders — "Thanks — your feedback
  was sent." Nothing else, because nothing else arrives (BR9.5).
- On 400: the field error names the field, the text stays.
- On 429: "You've reached the limit of five submissions an hour. Try again in about
  N minutes." where N comes from the response body (BR12.27), and the text stays.
- On 404 (unknown slug, door closed, or a 24-bit slug): "This link is not active."
  and no workspace name (BR12.28).
- Timeout 45 s before reporting failure, so the free instance's ~30 s wake is not
  rendered as a broken page (D4).
- No rating control in v1: the contract accepts one, but nothing asks for it and the
  page is a three-field form by design.

## The screen-state machine

```mermaid
stateDiagram-v2
    [*] --> loading
    loading --> populated: response, all panels have data
    loading --> empty: response reports empty
    loading --> partial: some panels have data
    loading --> error: request failed
    populated --> partial: a later run leaves one side empty
    partial --> populated: refetch with both sides
    partial --> empty: the whole payload reports empty
    populated --> loading: person refreshes, or a run reaches a terminal state
    partial --> loading: same
    empty --> loading: same
    error --> loading: the one remedy control
    error --> [*]: person leaves the surface
```

Text fallback: a surface starts in loading; a response settles it into populated,
empty or partial, and a failed request into error. Populated, empty and partial can
return to loading only when the person asks or a run finishes, and error can return
to loading only through its single remedy. A surface never moves from error straight
to populated, because that would mean a retry succeeded invisibly.

## WF10 — Boot, guard and the global shell

**Trigger.** The app loads at any path.

**Postconditions.** Either a bare surface, or the shell with one of the three
navigation items marked current, the workspace name visible, and the resolved role
applied to the controls.

```mermaid
sequenceDiagram
    participant B as Browser
    participant App as App shell
    participant Auth as Supabase Auth
    participant API as API

    B->>App: load path
    App->>App: read the stored token and theme
    alt no token
        App->>B: render S1 (or S6 if the path is /f/:slug)
    else token
        App->>Auth: getSession
        Auth-->>App: session or null
        alt expired or null
            App->>B: clear token, render S1 once
        else valid
            App->>API: GET /workspaces
            alt 401
                API-->>App: 401
                App->>B: BR12.24 single trip to S1
            else list
                API-->>App: workspaces with role and slug
                alt empty list
                    App->>B: redirect to S2
                else a workspace
                    App->>B: render the shell with that workspace
                end
            end
        end
    end
```

Text fallback: read the stored token; with none, the anonymous surface renders. With
one, resolve the Supabase session, then list the workspaces; an empty list redirects
to S2, a 401 takes the single trip to S1, and a list renders the shell with the
active workspace and its role.

**Steps.**

1. Apply the stored theme class before the first paint (BR12.20's token layer; no
   flash of the wrong theme).
2. Resolve the session. `bootstrapping` renders the shell skeleton, never a
   full-page spinner (BR12.3).
3. `GET /workspaces`. Pick the stored id if it is in the list, else the first
   (BR12.23).
4. Render the shell: skip link, workspace name, three navigation items with
   `aria-current`, account menu (workspace name, theme switch, sign out), one
   `main`, one announcement region.
5. Below 768 px the three items collapse behind a menu button that reports
   `aria-expanded`; the workspace name stays visible; the header stays sticky.

**Failure paths.**

| Condition | What the person sees |
|---|---|
| Supabase URL or key absent | One configuration sentence naming the environment variable; no demo identity, no silent success |
| `GET /workspaces` fails (not 401) | The shell with an inline sentence and Retry in the workspace slot; navigation disabled, because there is no tenant to scope it to |
| Stored theme value is unreadable | Light, and the stored value is replaced |
| Path unknown | The shell's "Page not found" with a link back to the dashboard |

## WF11 — Read the dashboard

**Trigger.** `/dashboard` renders, or the person refreshes it, or a run reaches a
terminal state.

**Postconditions.** One `ScreenState`, every figure carrying its sentiment-derived
label, and the run id the figures reflect visible in the summary line.

1. Render the shell and the panel skeletons; fire `GET /dashboard` once.
2. On 200: if `empty`, the empty state with its control (BR12.4); else populated.
   A view with no qualifying theme renders its own sentence and marks the surface
   partial (BR12.5).
3. Set `performance.mark('dashboard-rendered')` after the populated commit — the
   mark NFR3's measurement reads.
4. A member never sees Choose folder or Run analysis; a first-run trends panel says
   there is nothing to compare (BR12.7, BR12.8, BR5.5).

**Failure paths.** A 401 follows BR12.24. Any other failure renders the API's
sentence and one Retry, leaves the previous figures as they were, and never shows
zeroes (BR12.6).

## WF12 — Start and watch a run from the folder dialog

**Trigger.** `Choose folder` is pressed on S3 or S4.

**Preconditions.** The caller's role allows analysis; no watch is live.

```mermaid
sequenceDiagram
    participant P as Person
    participant D as Folder dialog
    participant API as API
    participant W as Run watch

    P->>D: choose a folder
    D->>D: keep .csv files, count the rest
    alt no files chosen
        D-->>P: nothing selected, Run stays disabled
    else files but no .csv
        D-->>P: "that folder has no .csv file", Run stays disabled
    else at least one .csv
        D-->>P: "n csv ready, m ignored", Run enabled
        P->>D: Run analysis
        D->>API: POST /feedback/run (multipart)
        alt 202
            API-->>D: runId, queued
            D->>W: store runId, close, navigate to the surface that opened it
            loop every 5 s
                W->>API: GET /feedback/runs/{runId}
                API-->>W: state and counts
            end
            W->>W: terminal state, refresh the dashboard once
        else 409, 403 or 422
            API-->>D: detail message
            D-->>P: the sentence, dialog stays open, files kept
        end
    end
```

Text fallback: the dialog filters the folder to `.csv`, distinguishes nothing chosen
from nothing readable, and keeps Run disabled in both; on 202 it stores the run id and
the watch polls every 5 s until a terminal state, when it refreshes the surface once.

**Steps and decisions.**

1. The folder picker is a dialog, not a route. `UploadDatasets.jsx`'s page becomes
   this component; the `webkitdirectory` attribute and the CSV filter are kept as
   they are, because they work.
2. The two disabled reasons are different sentences and both are rendered (BR1.6):
   "That folder has no files." and "That folder has files but no .csv file, so there
   is nothing to analyse."
3. On 202 the dialog closes and the surface shows the run bar immediately; the watch
   then polls (BR12.13) per C1. The SSE route the current code uses is not in C1 and
   is not called (contract amendment A3).
4. After 5 s with no change to state or counts the run bar adds "A cold start can
   take about 30 seconds the first time the API has been idle."
5. Three consecutive poll failures stop the watch, clear the stored id and render
   "The run status could not be read." with Retry — never a spinner that cannot end.
6. A 409 renders "A run is already in progress." and offers nothing to press; the
   422 renders the API's sentence about the upload.

## WF13 — Browse records and download a file

**Trigger.** S4 loads, a page control is pressed, or any of the three download
controls is pressed.

**Postconditions.** One page of 50 rows, or one saved file, and a control that
returns to idle.

```mermaid
sequenceDiagram
    participant P as Person
    participant S as Surface
    participant API as API

    P->>S: press Download PDF, Report CSV or Export records CSV
    S->>S: job = preparing, control disabled, label "Preparing…"
    S->>API: authenticated GET, responseType blob
    alt 200
        API-->>S: bytes and Content-Disposition
        S->>S: object URL, detached anchor click, revoke
        S-->>P: the file, control back to idle
    else 409 or 403
        API-->>S: detail sentence
        S-->>P: the sentence beside the control, control now labelled Retry
    end
```

Text fallback: the control enters preparing, the file is fetched through the
authenticated client as bytes, the filename is taken from the response, the browser
saves it and the object URL is revoked; a refusal renders beside the control and the
control becomes Retry.

**Steps.**

1. Paging is server-side at `size=50`; next and previous are disabled at the
   boundaries and the line reads "Showing n of total record(s)" (BR12.12).
2. Search and the two selects filter the page in hand; their placeholder and label
   say "this page", and the filtered count is shown beside the total.
3. A download is a blob fetch with the bearer token (BR12.16). The two report files
   and the records export are three distinct jobs with three distinct filenames
   (D8).
4. A record with no sentiment renders "Not analysed yet", never an empty chip.

**Failure paths.** A failed page load keeps the previous page and offers Retry. A
failed download keeps the control usable. A 403 on the records export is rendered as
U3's sentence — a member never reaches this control through the UI, and if the route
is called anyway the message is the API's (BR12.8).

## WF14 — Manage the team and delete the workspace

**Trigger.** `/team` renders, or a role is changed, a member removed, or Delete
workspace is confirmed.

1. Render the caller's own membership — name, email and role from the session and
   `GET /workspaces` — plus any row a member-list route would return. With D10 open,
   that is one row, and the screen says "You are the only member of this workspace."
2. Role change (when a non-owner row exists): the select is optimistic only to the
   extent of disabling itself while the PATCH runs; a failure restores the previous
   value and renders the API's sentence on that row, and the row stays (BR12.9).
3. Remove (when a non-owner row exists): confirmation naming the person; a failure
   keeps the row.
4. Delete: owner only. The dialog names the workspace, states what is removed
   (feedback records, themes, recommendations, reports, the workspace itself), and
   requires the slug typed exactly (BR10.9). Confirm is disabled until the typed
   value matches, and the match is also the API's check — the client does not send a
   confirmation it knows is wrong (BR12.8).
5. On 204: clear the workspace from `SessionBoot`, select none, navigate to `/signin`,
   and announce "Workspace deleted."

**Failure paths.** 400 on the confirmation keeps the dialog open and marks the
field. 403 renders "Only the owner can delete this workspace." and closes nothing.
404 renders "That workspace no longer exists." and returns to S1, because the
workspace the screen was about is gone.

## WF15 — A visitor submits feedback

**Trigger.** A visitor opens `/f/<slug>` and presses Send.

```mermaid
sequenceDiagram
    participant V as Visitor
    participant P as Public page (S6)
    participant API as API (U2)

    V->>P: open /f/{slug}
    P-->>V: title, three fields, privacy sentence, Send
    V->>P: Send
    P->>P: empty message? field error under the textarea, text kept
    P->>API: POST /public/{slug}/feedback (45 s timeout)
    alt 201
        API-->>P: status accepted
        P-->>V: form cleared, "Thanks — your feedback was sent."
    else 400
        API-->>P: detail.field and sentence
        P-->>V: the field marked, text kept
    else 429
        API-->>P: retry seconds in the body
        P-->>V: "Try again in about N minutes.", text kept
    else 404
        API-->>P: not found
        P-->>V: "This link is not active." and no workspace name
    end
```

Text fallback: the page renders the name, the three fields and the privacy sentence;
Send validates the message locally, posts with a 45-second allowance, and renders
exactly one of accepted, field error, rate limit with a time, or not active — keeping
the visitor's text except on success.

**Steps.** The message is required and checked locally before the call, so the
visitor is not made to wait for a trivially empty submit; everything else is the
API's decision. The acknowledgement clears the message and the name and email
fields, announces through the page's own `role="status"` node (the public surface has
no shell region), and never renders a record id.

## Payloads the client consumes

No new table, no new route of its own beyond the six paths. The client reads:

| Response | Fields relied on | Used by |
|---|---|---|
| `GET /workspaces` | `id`, `name`, `slug`, `role` | S2, S3, S4, S5 and the shell |
| `GET /dashboard` | `runId`, `empty`, `message`, `metrics.{csat,nps,sentiment,records}`, `loved[]`, `complained[]`, `recommendations[]`, `trends[]`, `counts`, `files[]` | S3, S4 |
| `GET /feedback` | `records[]`, `total` | S4 |
| `POST /feedback/run` | `runId`, `state` | the folder dialog |
| `GET /feedback/runs/{runId}` | `state`, `counts`, `files[]`, `error` | the run watch |
| `POST /public/{slug}/feedback` | `status` on 201; `detail.field`, `detail.message`, `detail.retrySeconds` on 4xx | S6 |

The client ignores unknown fields (contract rule 3) and never derives a figure the
response did not send.

## Performance — how NFR3 is met

NFR3 is a 5 s p95 dashboard render over 1,500 analysed records on a warm instance.
It is met by three choices, each made here rather than deferred:

| Choice | What it is | Why it is the decision and not an optimisation |
|---|---|---|
| **Payload shape** | The dashboard reads `GET /dashboard`, which returns aggregates — themes above the threshold, one recommendation per complaint theme, one trend point per changed theme. At 1,500 records that is tens of objects, not 1,500. | If the client fetched records to compute its own figures, the cost would grow with the workspace and no rendering trick would save it. The separation is the guarantee. |
| **Pagination** | Records are only ever fetched by S4, 50 at a time, by contract. The dashboard never calls `/feedback`. | Keeps the one heavy list off the one measured screen. |
| **Rendering choice** | One fetch per surface entry; one refresh at a terminal run state; no chart library (the panels are ordered lists, as the mockups specify); the 500 ms elapsed clock lives in the run bar, not in the page; each surface is a lazy route so S1 does not load S3. | The current `Dashboard.jsx` ticks a page-level `useState` twice a second, re-rendering every list. That is the difference between a fast dashboard and a slow one at this size, and it is a structural fix. |

Ceilings stated for Build and Test to verify, not aspirations:

- The `/dashboard` JSON at 1,500 analysed records is under 50 KB and under 100
  objects; a response larger than that is a payload defect, not a client problem.
- Initial authenticated JavaScript is at most 200 KB gzip, with each surface in its
  own chunk.
- The measurement: 20 consecutive loads on a warm instance, timing navigation start
  to the `dashboard-rendered` mark, p95 ≤ 5,000 ms, recorded with the other NFR
  evidence. `recharts`, `three`, `@react-three/*` and `framer-motion` remain in
  `package.json` but are imported by nothing in the v1 bundle; removing them is
  optional cleanup, not a design dependency.

The free host's ~30 s cold start is excluded from NFR3 and is stated in the UI when
it is being waited out (WF12 step 4, U1's BR1.10).

## Accessibility — held by convention, not by intention

Each of NFR5's clauses is bound to a mechanism that fails loudly when broken:

| Clause | Mechanism | Where it can fail and be caught |
|---|---|---|
| Keyboard operable | Native elements only, from six primitives (`Button`, `Field`, `Panel`, `StatusMessage`, `Modal`, `DataTable`); no `role="button"` and no click handler on a non-interactive element | The source scan below, plus the keyboard pass |
| Visible focus ring | One `:focus-visible` rule in `index.css` — 3 px, offset 2 px, a token at 3:1 in both themes; components do not set outline utilities | A vitest source scan fails on `outline-none` without an accompanying `ring`, so a component cannot silently opt out |
| No colour-only meaning | A tone is never a prop on its own: `SentimentChip` takes a sentiment value and renders its word; `TrendRow` takes a direction and renders "up 40%"; `FileOutcome` renders the outcome word. The icon is `aria-hidden` beside the word | The prop shape makes a wordless tone unrepresentable |
| 4.5:1 text, 3:1 non-text | Colour is applied through semantic tokens (`ink`, `muted`, `line`, `accent`, `positive`, `negative`, `warning`, `surface`, `canvas`) resolved by CSS variables per theme; a raw palette utility is not used for text | The pair is measured once per theme; a failure is fixed in the token, not per screen |
| Structure and announcements | `Page` renders the single `h1`; panels are `section` + `aria-labelledby`; tables are native with `<th scope>`; the shell owns the single `aria-live` region; the skip link is the first focusable element | The heading and region rules are component-level, so a screen cannot add a second `h1` without editing the primitive |
| Targets and layout | `min-h-11` on every control (44 px), one column below 768 px, 1240 px content cap, `prefers-reduced-motion` disabling all but opacity | Breakpoint review at 320, 768, 1024 and 1440, and 200% zoom |

The two automated checks that need no new dependency — the focus source scan and a
jsdom test asserting every interactive element on each surface has an accessible
name — land with the tests the first Bolt adds, alongside `vitest` and
`@testing-library/react`, which the team's Testing Posture already names.

## What happens to the existing frontend

Per file. "Absorbed" means the behaviour survives inside a new component and the old
file is deleted; "rewritten" means the file keeps its path and changes shape.

| File | Decision | What happens |
|---|---|---|
| `pages/Dashboard.jsx` | **Rewritten** | Keeps the payload contract and the two-view layout it already renders correctly. Split into `pages/Dashboard.jsx` (composition) plus `components/MetricCard`, `ThemePanel`, `TrendRow`, `RecommendationsPanel`, `RunBar`, `RunProgress`, `Skeleton`. Three changes of substance: the clock moves into `RunBar`; the previous run stays visible during a live run; the report download controls are added. The `runStream` import is dropped. |
| `pages/UploadDatasets.jsx` | **Absorbed, then deleted** | Its folder logic — `webkitdirectory`, the `.csv` filter, the two disabled messages, the file list with sizes — becomes `components/FolderPickerDialog.jsx`. `/dashboard/upload` redirects to `/feedback`. |
| `pages/FeedbackAnalysis.jsx` | **Rewritten** as `pages/Feedback.jsx` | Keeps server paging at 50, the honest "this page" framing of search and filters, and the "not analysed yet" chip. Gains the run bar, the per-file results, the public-submissions block, the public link and the export control. |
| `pages/SignIn.jsx` | **Rewritten** | The field-error mapping and the two-step logic are kept; the step becomes the `/workspace/new` route, sign-up becomes a mode, and the dark-only palette becomes the token theme. |
| `pages/Login.jsx` | **Retired** | A duplicate of `SignIn.jsx`; `/login` redirects. |
| `pages/Register.jsx` | **Retired** | Sign-up is a mode of S1; `/register` redirects. |
| `pages/Landing.jsx` | **Retired** | The marketing page is out of scope by name; `/` redirects by session. |
| `pages/Integrations.jsx` | **Retired** | Out of scope by name; its fake API key and embed snippet are removed with it. |
| `pages/Settings.jsx` | **Replaced** by `pages/Team.jsx` | The member tab becomes S5. The database and key tabs are not v1 surfaces, and the fake invite path is what U3 deferred. |
| `pages/Reports.jsx` | **Retired** | It builds a `localhost` download URL with a fabricated `rep-<timestamp>` id and returns without a file. S7 is two controls on S3; `/dashboard/reports` is not routed. |
| `components/Sidebar.jsx` | **Retired** | Replaced by the header navigation of `mockups.md`; the hardcoded "Lunetron Enterprise" label and the fixed 64 px offset go with it. |
| `components/Navbar.jsx` | **Rewritten** as `components/AppHeader.jsx` | Workspace name as the tenant cue, three navigation items, account menu with theme and sign out. The `'OWNER'` default for an absent role is removed (BR12.7), as is the "Supabase Active" pill, which is a build detail. |
| `components/Canvas3D.jsx` | **Retired** | 3D is excluded; nothing imports it after `Landing.jsx` goes. |
| `layouts/DashboardLayout.jsx` | **Rewritten** as `layouts/AppShell.jsx` | Skip link, header, one `main`, the announcement region, the 1240 px cap, the mobile menu state. |
| `services/api.js` | **Rewritten** | Adds `memberApi` (role change, removal, leave), `reportApi.download(format)` and `exportApi.records()` as blob calls, and `publicApi.submit(slug, body)` with a 45 s timeout on its own instance (no bearer token, no workspace header). The token and workspace interceptors stay, and the workspace header is only sent when the id resolved in this session (BR12.23). No member-list helper is added, because no route lists members (D10). |
| `services/runStream.js` | **Retired** | Calls `/feedback/runs/{id}/stream`, which is not in C1; the watch polls (A3). Deleting it removes the second progress mechanism that would otherwise double-request. |
| `services/supabaseClient.js` | **Kept** | Unchanged. |
| `context/AuthContext.jsx` | **Rewritten** | The demo-user fallback is removed: a missing Supabase configuration is rendered as a configuration error, because a silent demo identity would bypass the session entirely and produce a client that looks signed in while the API refuses every call. Field errors from Supabase are mapped as they are today. |
| `context/WorkspaceContext.jsx` | **Rewritten** | Becomes `SessionBoot`: role from the API, workspace validation, no `memberFeature` stub that reports "ships with the team unit", no invented member list. Members come from the API or the screen says the list could not be read. |
| `App.jsx` | **Rewritten** | The six routes, the redirects above, route-level lazy imports, and the guards. `ProtectedRoute`'s full-page spinner becomes the shell skeleton. |
| `index.css` | **Rewritten** | Keeps the three Tailwind layers; adds the token variables for both themes, the single `:focus-visible` rule, the reduced-motion block and the skip-link styles; removes `glass-panel`, `glass-panel-dark`, `gradient-border` and the custom scrollbar, which are decoration the direction excludes. |
| `tailwind.config.js` | **Kept, extended** | `darkMode: 'class'` stays. The semantic colours are added as `var(--…)` aliases so a theme change is one class on `<html>`. The `glass`/`premium`/`glow` shadows stay defined for compatibility but are used by nothing (the mockups retire them); the `float`/`pulse-slow` animations are not used. |
| `src/App.css` | **Retired** if unreferenced | Its rules are superseded by `index.css`. |

No dependency is added. The four that become unused (`three`, `@react-three/fiber`,
`@react-three/drei`, `framer-motion`) and `recharts` are left installed and
unimported; removing them from `package.json` is safe but not required by this
design.

## Contract amendments this design requires

Decisions, each with an owner. The first is additive and the client tolerates its
absence; the rest are the client stating what it already sends or reads.

| # | Contract | Change | Owner | Why |
|---|---|---|---|---|
| A1 | C1 — `GET /workspaces` | Add `allowPublicSubmissions: boolean` to each workspace. Additive, so a consumer that ignores it is unaffected. | U1 | S4 can then say whether the public page is open instead of showing a link that answers 404. The client treats a missing field as `unknown` and shows the caveat sentence rather than a false claim. |
| A2 | C1 — `GET /feedback` | The body is named as `{records, total, page, size}`. The contract says "with total and page" and does not name the array. | U1 | The client renders `records` and `total`; the shape is already the implemented one and needs to be written down. |
| A3 | C1 — run progress | U5 consumes polling only. `/feedback/runs/{runId}/stream` is not part of C1 and no client calls it. | U1 (may keep or remove the route) | One progress mechanism, agreed where it is declared rather than where it is convenient. |
| A4 | C3 — `DELETE /workspaces/{workspaceId}` | The confirmation is the **query parameter** `?confirm=<slug>`, not a request body: U3 built it that way because several proxies drop a `DELETE` body, and BR10.9's "field `confirmation`" is the error's field name, not its transport. | U3 (as built, 2026-11-29) | The client must send what the route reads; a body would be silently ignored and every delete would answer `400`. |
| A5 | C4 — `GET /reports/{format}` | A `Content-Disposition` filename and a `409` when no run has completed are relied on. No change if already true; recorded because the client's three download states are built from them. | U4 | The filename decides what the person's file is called, and the 409 is the "no report yet" sentence. |
| A6 | C2/C9 — public submit | Adopted as U2 recorded it: 45 s client timeout, the 429 wait in the body, `detail.field` naming the field. | U2 (recorded), U5 (implemented) | U2's D4 is this Unit's obligation; it is discharged here. |

## Acceptance scenarios

| ID | Owner | Given | When | Then |
|---|---|---|---|---|
| AC1.1.1 | U5 renders, U1 decides | no account | a valid email and password are submitted in sign-up mode | the person is signed in and lands on S2 |
| AC1.1.2 | U5 renders, U1 decides | a valid name on S2 | Create is pressed | the person is the owner and lands on the dashboard |
| AC1.1.3 | U5 renders | a taken email, or an empty password | the form is submitted | the failing field is marked and every typed value is still there |
| AC1.2.3 | U5 | a signed-in member | the Team screen opens | there is no invite form and no role control on any row they can see |
| AC1.2.4 | U5 | a signed-in admin | the Team screen and the dashboard open | Run analysis is present, and a role control appears on any non-owner row |
| AC1.2.5 | U5 | a signed-in member | the dashboard, feedback and a report open | the workspace's data renders for them |
| AC1.2.1, AC1.2.2 | u3-team-and-data (deferred) | — | — | not reachable in v1: no route creates a member, and S5 states it (D6) |
| AC1.3.1 | U5 | no folder chosen | the dashboard loads | Run analysis is not rendered for a member and is disabled for owner and admin |
| AC1.3.5, AC1.3.6 | U5 renders, U1 decides | an empty folder, then a folder with no readable CSV | each is chosen | two different sentences, and Run analysis stays disabled in both |
| AC1.3.8 | U5 renders | a folder mixing `.csv` and other files | it is chosen | the dialog counts the ignored files and sends only the `.csv` ones |
| AC1.4.2 | U5 renders, U1 decides | a corrupt file among readable ones | the run completes | that file is named and the surface is marked partial |
| AC1.5.1 | U5 renders | a completed run | the dashboard opens | both views, the three figures and the recommendations render with no error state |
| AC1.5.2 | U5 renders, U4 serves | a completed run | both report controls are pressed | a PDF and a CSV are saved, each in the preparing → ready path |
| AC1.6.1 | U5 renders, U3 serves | an owner or admin | Export records CSV is pressed | the eight-column CSV is saved |
| AC1.6.3 | U5 | a member | the feedback screen, then the Team screen, open | no export control appears, and no delete control appears |
| AC1.6.4 | U5 renders, U3 refuses | an admin | the workspace-data section is read, or the delete route is called directly | no delete control appears, and the API's refusal is rendered with its sentence |
| AC2.1.2 | U5 renders | themes above the threshold | the views render | every qualifying theme appears with its category word and mention count |
| AC2.1.3 | U5 | the metrics | they render | each carries the words "sentiment-derived" |
| AC2.1.4 | U5 | both views | they render | same heading level, same width, neither collapsed, neither defaulted shut |
| AC2.1.5 | U5 renders | records with a neutral sentiment | the records and views render | neutral is shown as neutral, never omitted |
| AC2.1.7 | U5 renders | a record's category | it is displayed | exactly one value from the fixed set is shown, and nothing else |
| AC2.2.1 | U5 renders | recommendations | the panel renders | each is ranked and shows its theme and its evidence |
| AC2.3.1 | U5 renders | themes whose frequency changed | the trends panel renders | each is named with a word for its direction and its percentage |
| AC2.4.1–AC2.4.3 | U4 composes, U5 launches | a completed run | the PDF control is pressed | the PDF is saved; the satisfaction figures inside carry the label (U4's check) |
| AC2.5.1 | U5 | no analysis yet | the dashboard loads | the empty state explains how to start and offers the control |
| AC2.5.2 | U5 renders, U1 decides | the analysis service fails | the run ends | the failure renders with Retry and no substitute figure appears |
| AC2.5.3 | U5 | only one view has themes | the dashboard renders | the empty side says so and the loaded side stays |
| AC2.5.4 | U5 | a run is in progress | the dashboard is open | the panels are replaced by the run's progress, the page is not left blank, and **no figure from the previous run is visible** (BR12.14) |
| AC3.1.1 | U5 renders, U2 serves | a workspace's public link | it is opened | the form appears with no sign-in and no shell |
| AC3.1.2 | U5 renders, U2 refuses | an empty message | Send is pressed | the field is marked and the typed values are kept |
| AC3.1.3 | U5 renders, U2 decides | a valid message | Send is pressed | a confirmation renders and the form clears |
| AC3.1.4 | U5 | any accepted submission | the response returns | only a sentence is rendered; no id, count or record |
| AC3.2.1 | U5 | the form | it is read | the sentence says name and email are optional and not analysed, next to the fields |
| AC3.3.1 | U2 decides, U5 renders | five submissions in an hour | a sixth is sent | "Try again in about N minutes." with N from the response body, and the text kept |
| AC4.3.3 | U5 | any request or navigation | its URL is inspected | it carries no email, phone, customer name or search term |
| AC4.4.1 | U5 | any screen | it is navigated by keyboard | every action is reachable, in visual order, with the visible ring |
| AC4.4.2 | U5 | a 320 px viewport | the product is used | navigation collapses to a menu button and nothing is clipped |
| AC4.4.3 | U5 | a 1440 px viewport | the product is used | content stops at 1240 px and nothing overlaps |
| AC4.4.4 | U5 | any status indicator | it is read, in either theme, with colour removed | a word carries the meaning and text contrast is at least 4.5:1 |
| AC4.5.1 | every Unit | a change is ready to merge | the suite runs | the floor holds and a red suite blocks the merge |

## NFR posture

| Concern | How this Unit meets it |
|---|---|
| NFR3 — 5 s p95 dashboard | Aggregates only, records paged elsewhere, one fetch per entry, the clock isolated, lazy routes; ceilings and the 20-load measurement stated above |
| NFR5 — WCAG 2.1 AA | The convention table above: native primitives, one focus rule with a source scan, word-with-tone props, token-resolved contrast, one `h1` and one live region, 44 px targets |
| NFR8 — 320 to 1440 px | Single column below 768, menu button, two panels at 1024+, 1240 px cap, the records table scrolling in a labelled region rather than restacking |
| NFR4 — no personal data in URLs | BR12.25: workspace by id in header or path, filters and search in memory, downloads by blob (which also keeps the token out of URLs) |
| NFR6 — failures visible, no substitute data | BR12.6, BR12.9, BR12.13: every failure has a sentence and one remedy, and no zero is rendered for an absent figure |
| NFR1 — session validated | The client sends the bearer token on every authenticated call and renders a 401 as one trip to S1; it never treats a rendered screen as proof of a session |
| NFR2 — tenant isolation | One active workspace, taken from the session's own list, sent as `X-Workspace-Id`; no surface ever requests a second workspace's data |
| NFR7 — coverage floor | The client's tests cover each surface's five states, the role projection, the run watch's stop rule, the download states and the public page's four refusals — happy path plus two edge cases per file, per the team's posture |
| Cold start | The run bar states it after 5 s; the public form allows 45 s; neither is presented as a failure |

## Dependencies and gaps this design records

| ID | Owner | What must exist, and why the client cannot supply it |
|---|---|---|
| D5 | u1-walking-slice / u2-public-form | No contracted route reads or writes `allow_public_submissions`. The client shows the public link with a caveat and renders the 404 the API returns. Without a route, the walkthrough's public-submission step (AC1.5.3) cannot be reached in a deployed environment until the setting is opened outside the client. |
| D6 | u3-team-and-data | Invitations are deferred, so AC1.2.1 and AC1.2.2 are unreachable in v1; S5 ships without the form and says so once. |
| D7 | u1-walking-slice | `GET /feedback` must return `records` and `total` (A2); the client renders nothing else for the list. |
| D8 | u4-reports | The report CSV and the records CSV must keep distinct `Content-Disposition` filenames, because the client labels them "Report CSV" and "Records CSV" and a person must be able to tell the saved files apart. |
| D9 | u2-public-form | The public page's `404` must be the same shape for an unknown slug and a closed door, so the client renders one sentence for both (BR12.28). |
| D10 | u3-team-and-data | C3 has no member-list route, so S5 can render only the caller's own membership. Role change and removal are specified and tested but cannot appear until a `GET /workspaces/{id}/members` exists. The alternative — inventing rows — is refused by BR12.1. |

## Open questions carried into NFR Requirements

1. **The bundle budget's enforcement.** The 200 KB gzip ceiling and the per-surface
   chunk split are stated; whether the build fails on a breach, and where the
   measurement lives, is the NFR stage's decision (NFR13.x).
2. **`axe-core` as a dev dependency.** The two dependency-free checks are specified.
   A third-party scanner would be a new dependency, so it is proposed to the NFR
   stage rather than adopted here (NFR13.x).
3. **The 20-load harness.** The `dashboard-rendered` mark is the client's obligation;
   the harness that performs 20 loads and reports a p95 belongs to the NFR and Build
   and Test stages (NFR13.x).
