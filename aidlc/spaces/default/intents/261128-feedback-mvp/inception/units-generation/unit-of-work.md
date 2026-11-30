# Unit of Work

**Stage:** Units Generation · **Date:** 2026-11-28
**Upstream:** `inception/domain-design/components.md`, `inception/domain-design/decisions.md`, `inception/requirements-analysis/requirements.md`, `inception/user-stories/stories.md`

Units are vertical slices (Q1 A). The backend Units deploy together; the web shell deploys separately (Q2 A). This document records what each Unit owns and how big it is; it does not pick a build order — Delivery Planning does that from the dependency DAG.

| Unit ID | Directory | Name | Kind | Deployment | Complexity |
|---|---|---|---|---|---|
| U1 | `u1-walking-slice` | Walking slice | service | shared backend (Render) | L |
| U2 | `u2-public-form` | Public feedback form | service | shared backend (Render) | S |
| U3 | `u3-team-and-data` | Team and workspace data | service | shared backend (Render) | M |
| U4 | `u4-reports` | Reports and report CSV | service | shared backend (Render) | M |
| U5 | `u5-web-client` | Web client | ui | standalone (Vercel) | L |

## U1 — Walking slice (`u1-walking-slice`, service, L)

**Owns:** IdentityAccess's rules — session validation, workspace scoping, membership and role primitives, and the deletion transaction — plus FeedbackIntake (folder read, CSV parse, dedupe), TextAnalysis (masking, provider call), IssueTracking (themes, ranking, both views, metrics), RecommendationEngine, TrendAnalysis, and the slice screens that let the person run the walkthrough.

**Delivers:** the full path — sign in, create a workspace, choose a folder, press Run analysis, see top-good and top-bad, see recommendations and trends, with real data.

**Boundaries:** it owns the identity rules; U3 owns the member and delete HTTP surfaces that call them. It carries the slice's screens only; U5 owns the complete shell and absorbs them. It calls U4's report contract for the PDF and CSV the walkthrough needs, and U2's route for public submissions, rather than implementing either.

**Constraints:** the session is validated server-side on every request; masking happens before the provider call; PostgreSQL is the only store of record; the run is idempotent; the dashboard states a cold start rather than looking hung.

**Why it is the first Unit:** the team affirmed a walking skeleton. A slice that stops at a layer cannot be verified on real data, and this repository has never been verified end to end.

## U2 — Public feedback form (`u2-public-form`, service, S)

**Owns:** the unauthenticated submission path inside FeedbackIntake, and the rate limiter.

**Delivers:** a workspace-scoped public page that accepts a message plus optional name and email, binds the submission to the workspace in its URL, refuses the sixth submission per address per hour with HTTP 429, and never sends name or email to analysis.

**Boundaries:** it is the only unauthenticated write and it reads nothing back. It does not render the authenticated feedback screen, which U1 built.

**Constraints:** the workspace is identified by the page URL; the response is an acknowledgement only.

## U3 — Team and workspace data (`u3-team-and-data`, service, M)

**Owns:** IdentityAccess's membership and deletion surfaces, and ReportingExport's per-record export.

**Delivers:** invite a member with a role, change a role, remove a member, export the records CSV with its eight columns, and delete the workspace with a confirmation that cascades through the `WorkspaceDeleted` event.

**Boundaries:** deletion is initiated here but executed by each owning component; this Unit does not remove other components' rows itself. It does not produce the report (U4).

**Constraints:** owner-only delete, owner-or-admin export, member sees neither; an admin calling delete directly is refused with a visible error.

## U4 — Reports (`u4-reports`, service, M)

**Owns:** ReportingExport's document composition.

**Delivers:** the six-section PDF report and the report CSV, both labelled sentiment-derived where they show satisfaction figures, both readable only by an authorized role.

**Boundaries:** it does not own the per-record export (U3) and does not compute themes, recommendations or trends — it reads them.

**Constraints:** the two documents must remain distinguishable, and the report reflects the last completed run.

## U5 — Web client (`u5-web-client`, ui, L)

**Owns:** WebClient.

**Delivers:** every screen — sign-in, workspace setup, dashboard, feedback, team, public form and the report entry points — with the global shell, the light/dark toggle, role-based control visibility, the five screen states, and WCAG 2.1 AA behaviour at 320–1440px.

**Boundaries:** it holds no business rule that the backend also enforces; the backend is the authority for permissions and validation.

**Constraints:** plain `.jsx` on Vite with Tailwind; no TypeScript, no second CSS framework, no 3D or decorative effects.

## Component ownership across Units

Every domain component has exactly one owning Unit. A Unit that needs another component's behaviour calls that Unit's contract; it does not re-implement the rule.

| Component | Owning Unit | Other Units that call it |
|---|---|---|
| WebClient | U5 | U1 carries only the slice's screens, handed to U5's shell |
| IdentityAccess | U1 | U2 (workspace binding), U3 (membership and delete), U4 (role check), U5 (session) |
| FeedbackIntake | U1 | U2 (public submission path), U4 (records for the report export) |
| TextAnalysis | U1 | none — no other Unit may reach the provider |
| IssueTracking | U1 | U4 (themes), U5 (reads) |
| RecommendationEngine | U1 | U4 (recommendations) |
| TrendAnalysis | U1 | U4 (trends) |
| ReportingExport | U4 | U3 (per-record export calls U4's export contract and permission check) |

**Declared exception to the single-UI-Unit answer:** U1 carries the slice's screens so the walking skeleton runs end to end before U2–U5 begin; U5 then owns the complete shell and absorbs those screens. This is the one place the vertical-slice grouping and the one-frontend-Unit answer meet, and it is deliberate.

## Cross-cutting constraints

- Every backend Unit validates the session and scopes to a workspace.
- Only U1's TextAnalysis may reach the model, and only after masking.
- No Unit reintroduces the in-memory store or demo seeding.
- The coverage floor (80% whole repository) applies to every Unit's own tests.
