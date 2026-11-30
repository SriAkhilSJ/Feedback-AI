# Entities — u5-web-client

**Upstream:** `inception/units-generation/unit-of-work.md` (the U5 definition and the absorption note), `inception/requirements-analysis/requirements.md` (FR1.1–FR1.4, FR3, FR5, FR6, FR7, NFR3–NFR8), `inception/user-stories/stories.md` (the UI criteria and the five screen states), `inception/refined-mockups/mockups.md` (S1–S7 and the token set), `inception/refined-mockups/design-system-mapping.md`, `inception/contract-design/contract-summary.md` (C1, C3, C4, C9 and the error/timeout table), `construction/u1-walking-slice/functional-design/` (BR1–BR8), `construction/u2-public-form/functional-design/` (BR9 and dependency D4), `construction/u3-team-and-data/functional-design/` (BR10 and the no-invite decision)

This Unit owns no table and no stored row. Everything below is state the client
holds for the length of a page view or a session, plus the one choice it persists.
The distinction matters: none of these entities is a second source of truth for
anything the backend already decides. Where a value exists on the server, the
client's copy is a **rendering of a response**, and its only authority is how it is
shown.

## Surface — the route table

The unit's primary entity is the set of surfaces, because the first design question
was which ones exist. A surface is a route, its guard, and the requests it is
allowed to make.

| Attribute | Type | Rule |
|---|---|---|
| `id` | string | `S1`–`S6`, the mockup's screen number; `S7` is a document, not a surface |
| `path` | string | `/signin`, `/workspace/new`, `/dashboard`, `/feedback`, `/team`, `/f/:slug` |
| `guard` | `anonymous` · `authenticated` · `workspace` · `none` | `workspace` means authenticated *and* an active workspace is resolved |
| `shell` | `full` · `bare` | `full` renders the global shell; `bare` is S1, S2 and S6 |
| `calls` | string[] | Contract routes only — every entry names a path from C1, C3, C4 or C9 |
| `nav` | boolean | Only Dashboard, Feedback and Team appear in the primary navigation |

**Invariant.** A surface whose `calls` would include a route no contract names is
not a surface in v1: it is not routed, not linked, and not stubbed. The route table
is therefore also the v1 scope statement.

## ScreenState — the five-state machine

One value per data-bearing surface, never two at once. It is the entity that makes
"loading and empty are where products ship thin" a build item rather than a hope.

| Attribute | Type | Rule |
|---|---|---|
| `name` | `loading` · `empty` · `populated` · `error` · `partial` | exactly one is active |
| `reason` | string, nullable | required for `error` and `partial`; a sentence, never a code |
| `remedy` | `{label, action}` nullable | required for `error`; at most one action |
| `stale` | boolean | true when the figures on screen are from an earlier completed run |

Transitions: `loading` may reach any of the other four; `error` reaches `loading`
only through its one remedy; `partial` and `populated` reach `loading` only when the
person asks for a refresh or a run reaches a terminal state. `empty` is not an
error, and `partial` is not `populated`.

## RoleProjection — what the caller's role hides

The client's copy of U3's capability matrix. It is a **projection**: it decides
what is rendered, and it decides nothing else.

| Attribute | Type | Rule |
|---|---|---|
| `role` | `owner` · `admin` · `member` | read from `GET /workspaces` for the active workspace; never defaulted, never cached across a role change |
| `canRunAnalysis` | boolean | owner, admin |
| `canExportRecords` | boolean | owner, admin (BR10.6) |
| `canManageMembers` | boolean | owner, admin |
| `canDeleteWorkspace` | boolean | owner only (BR10.9) |
| `canLeave` | boolean | admin, member; never the owner |
| `canReadReports` | boolean | every role (FR1.3) |

**Invariant.** Every field is derivable from `role` by one lookup table in one
module. No screen computes a capability inline, because two screens that each
decide are two answers to the same question.

## SessionBoot — the gate before the first screen

| Attribute | Type | Rule |
|---|---|---|
| `status` | `bootstrapping` · `anonymous` · `no-workspace` · `ready` · `failed` | `ready` requires a resolved user *and* an active workspace |
| `user` | object, nullable | Supabase user; the client never invents one |
| `workspaces` | array | from `GET /workspaces`, sorted by name as the API returns them |
| `activeWorkspaceId` | string, nullable | must appear in `workspaces`; a stored id that does not is discarded |
| `configError` | string, nullable | set when the Supabase URL or key is absent — the app says so instead of serving a demo identity |

`bootstrapping` renders a skeleton shell, not a full-page spinner: the shell is
what the person is waiting for, and drawing it immediately is the cheapest way to
make the wait honest.

## RunWatch — the polled run

| Attribute | Type | Rule |
|---|---|---|
| `runId` | string | from the `202` of `POST /feedback/run`, held in `sessionStorage` so a reload keeps watching |
| `state` | `queued` · `reading` · `analysing` · `completed` · `completed_no_usable_records` · `failed` | the API's own enum (C1 `RunStatus`) |
| `counts` | `{filesRead, rowsImported, rowsSkipped, duplicatesSkipped}` | rendered as given; never recomputed |
| `files` | array of `{name, outcome, rowsImported, rowsSkipped}` | the per-file result (BR1.12) |
| `elapsedSeconds` | integer | ticks inside the progress component only |
| `coldStart` | boolean | true after 5 s with no movement |
| `failures` | integer | 3 consecutive poll failures stop the watch |
| `stopReason` | string, nullable | set when the watch gave up, so the person is told why |

## RecordsPage — one page of records

| Attribute | Type | Rule |
|---|---|---|
| `page` | integer | 1-based; the contract's default is 1 |
| `size` | integer | 50; the contract allows 1–200 and the client does not raise it |
| `total` | integer | from the response, used for the page count and the "showing n of total" line |
| `rows` | `FeedbackRecord[]` | at most `size` |
| `search` | string | applied to `rows` only, never sent as a query parameter (BR12.25) |
| `filters` | `{sentiment, category}` | applied to `rows` only, and the control says so |
| `filteredCount` | integer | derived from `rows`, shown beside the total so the two are not confused |

## DownloadJob — one file at a time

| Attribute | Type | Rule |
|---|---|---|
| `kind` | `report-pdf` · `report-csv` · `records-csv` | the three files the product offers |
| `state` | `idle` · `preparing` · `ready` · `error` | one job per control; two controls may prepare at once |
| `filename` | string, nullable | taken from `Content-Disposition` when present, else a derived default |
| `message` | string, nullable | the API's sentence on `error`, kept verbatim |
| `blobUrl` | string, nullable | revoked as soon as the save starts |

## ThemeChoice — the one persisted value

| Attribute | Type | Rule |
|---|---|---|
| `value` | `light` · `dark` | light is the confirmed default (mockups) |
| `source` | `default` · `stored` | `prefers-color-scheme` is deliberately not consulted |
| `applied` | boolean | set by a class on `<html>` before the first paint |

## PublicPage — the anonymous surface's context

| Attribute | Type | Rule |
|---|---|---|
| `slug` | string | from the path; the only identifier on the page |
| `workspaceName` | string, nullable | rendered as the page title **only** when the page is served (AC3.1.1) |
| `door` | `open` · `not-active` · `unknown` | `not-active` on a `404`; `unknown` before the first submit |
| `submission` | `idle` · `submitting` · `accepted` · `invalid` · `rate-limited` | the form's own state machine |
| `retrySeconds` | integer, nullable | from the `429` body (D4), rendered as a time, not a header |
| `acknowledgement` | string, nullable | a sentence; the response carries nothing else (BR9.5) |

## Announcement — the single live region

| Attribute | Type | Rule |
|---|---|---|
| `id` | integer | monotonic, so a repeated message is still announced |
| `politeness` | `polite` · `assertive` | `assertive` only for a failure the person did not trigger |
| `message` | string | plain text, no markup |

One region lives in the shell. Screens publish to it; no screen renders its own
`aria-live` node, because several regions announce out of order.

## Relationships

```mermaid
erDiagram
    SESSION_BOOT ||--o| SURFACE : "gates"
    SESSION_BOOT ||--|| ROLE_PROJECTION : "projects"
    SURFACE ||--|| SCREEN_STATE : "renders one"
    SURFACE ||--o| RUN_WATCH : "may hold"
    SURFACE ||--o| RECORDS_PAGE : "may hold"
    SURFACE ||--o{ DOWNLOAD_JOB : "may hold"
    PUBLIC_PAGE ||--|| SCREEN_STATE : "renders one"
    SURFACE ||--o{ ANNOUNCEMENT : "publishes"
    THEME_CHOICE ||--|| SURFACE : "styles"
```

Text fallback: the boot resolves a session and an active workspace, and from the
workspace's role it projects one capability set. Each surface renders exactly one
screen state; the dashboard surface may also hold a run watch, the feedback surface
may hold a records page and up to three download jobs, and the public surface holds
the same screen-state entity without a session. Every surface publishes into the
shell's one announcement region, and every surface is styled by the single stored
theme choice.

## What this Unit deliberately does not create

- **A second source of truth for a permission, a metric or a state.** The API's
  answer is rendered; the client's copy never overrides it, and no client check is
  the only guard on an action (BR12.8).
- **A store of records.** No entity above keeps more than the current page of 50;
  the dashboard keeps aggregates, which is what makes NFR3 a payload property
  rather than a rendering trick.
- **A settings surface for the public door.** `allow_public_submissions` has no
  contracted read or write route, so the client does not build a control that
  cannot operate. It shows the link and says the page may answer "not active"
  until the workspace is opened — recorded as dependency `D5`.
- **A demo user, a seeded workspace or a mock member list.** The two existing
  fallbacks are removed rather than reshaped (see the file table in
  `functional-spec.md`).
