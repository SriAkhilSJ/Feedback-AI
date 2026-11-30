# Contract Summary

**Stage:** Contract Design · **Date:** 2026-11-28
**Upstream:** `inception/units-generation/unit-of-work.md`, `inception/units-generation/unit-of-work-dependency.md`, `inception/domain-design/components.md`, `inception/requirements-analysis/requirements.md`

## Contracts

| # | Provider Unit | Consumer | Mechanism | Owner |
|---|---|---|---|---|
| C1 | U1 `u1-walking-slice` | U5 `u5-web-client` | REST over HTTP, JSON | U1 |
| C2 | U2 `u2-public-form` | External: public web | REST over HTTP, JSON | U2 |
| C3 | U3 `u3-team-and-data` | U5 `u5-web-client` | REST over HTTP, JSON | U3 |
| C4 | U4 `u4-reports` | U5 `u5-web-client` | REST over HTTP, file download | U4 |
| C5 | U1 `u1-walking-slice` | U2 `u2-public-form` | in-process function contract | U1 |
| C6 | U1 `u1-walking-slice` | U3 `u3-team-and-data` | in-process identity primitives + synchronous workspace-deletion handler | U1 |
| C7 | U1 `u1-walking-slice` | U4 `u4-reports` | in-process read contract | U1 |
| C8 | System | Operator | `GET /health` (outside `/api`) | U1 |
| C9 | U2 `u2-public-form` | U5 `u5-web-client` | REST over HTTP, JSON — the public page's submit call | U2 |

## C1, C3, C4, C8 — the authenticated HTTP API

Base path `/api`, unversioned for v1. Credentials are held by Supabase Auth, which the SPA talks to directly; the API never receives a password. Every route except the public submission and `/health` requires `Authorization: Bearer <token>` and scopes to the caller's workspace.

```yaml
openapi: 3.0.3
info:
  title: Feedback AI API
  version: "1"
servers:
  - url: /api
security:
  - bearerAuth: []
paths:
  /auth/me:
    get:
      summary: Current user, workspace and role, resolved from the bearer token
      responses: { "200": { description: OK }, "401": { description: Unauthenticated } }
  /workspaces:
    get:
      summary: Workspaces the caller belongs to
      responses: { "200": { description: OK } }
    post:
      summary: Create a workspace (caller becomes owner)
      responses: { "201": { description: Workspace created and caller is owner }, "401": { description: Unauthenticated } }
  /workspaces/{workspaceId}/members:
    post:
      summary: Invite a member (owner or admin)
      parameters: [{ name: workspaceId, in: path, required: true, schema: { type: string } }]
      responses: { "201": { description: Invited }, "403": { description: Member may not invite }, "409": { description: Already a member } }
  /workspaces/{workspaceId}/members/{userId}:
    patch:
      summary: Change a role (owner or admin)
      parameters:
        - { name: workspaceId, in: path, required: true, schema: { type: string } }
        - { name: userId, in: path, required: true, schema: { type: string } }
      responses: { "200": { description: Updated }, "403": { description: Forbidden }, "409": { description: Last admin } }
    delete:
      summary: Remove a member (owner or admin)
      parameters:
        - { name: workspaceId, in: path, required: true, schema: { type: string } }
        - { name: userId, in: path, required: true, schema: { type: string } }
      responses: { "204": { description: Removed }, "403": { description: Forbidden } }
  /workspaces/{workspaceId}:
    delete:
      summary: Delete the workspace and everything in it (owner only)
      parameters: [{ name: workspaceId, in: path, required: true, schema: { type: string } }]
      responses: { "204": { description: Deleted, after every handler has run }, "403": { description: Admin or member refused } }
  /feedback/run:
    post:
      summary: Accept a set of uploaded CSV files and start one analysis run
      requestBody:
        required: true
        content: { multipart/form-data: { schema: { type: object, properties: { files: { type: array, items: { type: string, format: binary } } } } } }
      responses:
        "202":
          description: Run accepted
          content:
            application/json:
              schema: { $ref: '#/components/schemas/RunAccepted' }
        "403": { description: Member may not run analysis }
        "409": { description: A run is already in progress }
        "422": { description: No readable CSV in the upload }
  /feedback/runs/{runId}:
    get:
      summary: Run status with per-file results, counts and errors
      parameters: [{ name: runId, in: path, required: true, schema: { type: string } }]
      responses:
        "200":
          description: Run state; `state` is the terminal signal the poller waits for
          content:
            application/json:
              schema: { $ref: '#/components/schemas/RunStatus' }
        "404": { description: Unknown run }
  /feedback:
    get:
      summary: Records for the current workspace, paged by offset
      parameters:
        - { name: page, in: query, required: false, schema: { type: integer, minimum: 1, default: 1 } }
        - { name: size, in: query, required: false, schema: { type: integer, minimum: 1, maximum: 200, default: 50 } }
      responses: { "200": { description: OK, with total and page }, "401": { description: Unauthenticated } }
  /dashboard:
    get:
      summary: Both ranked views, the three satisfaction figures, recommendations, trends and the runId they reflect
      responses: { "200": { description: OK }, "401": { description: Unauthenticated } }
  /reports/{format}:
    get:
      summary: Download the report
      parameters:
        - { name: format, in: path, required: true, schema: { type: string, enum: [pdf, csv] } }
      responses: { "200": { description: File }, "403": { description: A caller outside the workspace is refused; every member role may read reports (FR1.3) }, "409": { description: No completed run } }
  /records/export:
    get:
      summary: Per-record CSV export (owner or admin); owned by U4
      responses:
        "200": { description: File }, "403": { description: A member may not export }
  /public/{workspaceSlug}/feedback:
    post:
      summary: Unauthenticated public submission (C2/C9)
      security: []
      parameters: [{ name: workspaceSlug, in: path, required: true, schema: { type: string } }]
      requestBody:
        required: true
        content: { application/json: { schema: { $ref: '#/components/schemas/PublicSubmission' } } }
      responses:
        "201": { description: Accepted, acknowledgement only }
        "400": { description: Message missing }
        "404": { description: Unknown workspace }
        "429": { description: Rate limited, Retry-After set }
components:
  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
  schemas:
    RunAccepted:
      type: object
      required: [runId, state]
      properties:
        runId: { type: string }
        state: { type: string, enum: [queued] }
    RunStatus:
      type: object
      required: [runId, state, files, counts]
      properties:
        runId: { type: string }
        state:
          type: string
          enum: [queued, reading, analysing, completed, completed_no_usable_records, failed]
        files:
          type: array
          items:
            type: object
            properties:
              name: { type: string }
              outcome: { type: string, enum: [ok, partial, unreadable] }
              rowsImported: { type: integer }
              rowsSkipped: { type: integer }
        counts:
          type: object
          properties:
            filesRead: { type: integer }
            rowsImported: { type: integer }
            rowsSkipped: { type: integer }
            duplicatesSkipped: { type: integer }
        error: { type: string }
    PublicSubmission:
      type: object
      required: [message]
      properties:
        message: { type: string, minLength: 1 }
        name: { type: string }
        email: { type: string, format: email }
        rating: { type: integer, minimum: 1, maximum: 5 }
```

`GET /health` is served at the root, not under `/api`, so a host health check reaches it without the prefix. It is unauthenticated, and its response is:

```yaml
HealthResponse:
  type: object
  required: [status, database_connected]
  properties:
    status: { type: string, enum: [healthy, degraded] }
    database_connected: { type: boolean, description: true only when a real query succeeds }
```

## C2 — the public boundary

`POST /api/public/{workspaceSlug}/feedback` is the only unauthenticated write. It returns an acknowledgement and never workspace data. It is limited to five submissions per source address per hour and answers `429` with `Retry-After` on the sixth. `name` and `email` are stored on the record and are excluded from the text sent for analysis.

## C6 — synchronous workspace deletion

Deletion is not an event and needs no cross-Unit handler call. `Workspace.delete` runs in one transaction: U1 removes the workspace row and its memberships, and every entity that references a workspace is removed by an `ON DELETE CASCADE` foreign key — `FeedbackRecord`, `ImportRun`, `Theme`, `ThemeMention`, `Recommendation`, `TrendPoint` and `Report`. The call returns `204` after the commit; a failure rolls back, so a workspace is never half-deleted. This supersedes the `WorkspaceDeleted` event language in `unit-of-work.md` and `components.md`: the cascade is the mechanism, and no consumer edge is added.

```yaml
contract: workspace-deletion
provider: U1
consumers: []
mechanism: database cascade inside one transaction
interface: Workspace.delete
input:
  workspaceId: string
output:
  deleted: boolean
errors: [Forbidden, NotFound]
failure: any non-success rolls back and returns 500 with no partial state
cascades: [FeedbackRecord, ImportRun, Theme, ThemeMention, Recommendation, TrendPoint, Report]
```

## C5, C7 — in-process contracts

```yaml
shared-schema: feedback-ai-internal
interfaces:
  - name: Intake.submit
    provider: U1
    consumer: U2
    input: { workspaceId: string, message: string, name: optional string, email: optional string, rating: optional integer, source: public }
    output: { feedbackId: string, accepted: boolean }
    errors: [WorkspaceNotFound, RateLimited]
  - name: Intake.recordsFor
    provider: U1
    consumer: U4
    input: { workspaceId: string, runId: optional string }
    output: [FeedbackRecord]
  - name: Insight.dashboard
    provider: U1
    consumer: U4
    input: { workspaceId: string }
    output: { runId: string, loved: [Theme], complained: [Theme], metrics: { csat: number, nps: number, sentiment: number }, recommendations: [Recommendation], trends: [TrendPoint] }
  - name: Membership.assign
    provider: U1
    consumer: U3
    input: { workspaceId: string, userId: string, role: admin_or_member }
    output: { membershipId: string }
    errors: [Forbidden, LastAdmin]
  - name: Membership.changeRole
    provider: U1
    consumer: U3
    input: { workspaceId: string, userId: string, role: admin_or_member }
    output: { membershipId: string }
    errors: [Forbidden, LastAdmin]
  - name: Membership.remove
    provider: U1
    consumer: U3
    input: { workspaceId: string, userId: string }
    output: { removed: boolean }
    errors: [Forbidden, OwnerImmutable]
  - name: Workspace.delete
    provider: U1
    consumer: U3
    input: { workspaceId: string }
    output: { deleted: boolean }
    errors: [Forbidden]
```

`admin_or_member` and `optional` are documented constraints, not literals: the implementation validates the role against the two allowed values and treats a missing optional field as absent.

## Error, timeout and retry behaviour

| Boundary | Timeout | Retry | Failure surfaced as |
|---|---|---|---|
| SPA → API | 30 s, except a run 202 which returns at once | none automatic; the person presses Retry | inline message with an action |
| Run polling | 5 s per poll, polls until the run finishes | the poll itself repeats | progress with a cold-start note |
| API → model provider | 30 s connect, 60 s read, per record batch | one retry with backoff on 429 and 5xx | "analysis service did not respond" with Retry |
| Public form → API | 15 s | none | message with retry timing |
| Workspace deletion handlers | 30 s each, in one transaction | none; a failure rolls back | 500 with no partial deletion |

## Payload types

```yaml
types:
  FeedbackRecord: { feedbackId: string, text: string, submittedAt: date-time, rating: optional integer, customerName: optional string, sentiment: optional string, sentimentScore: optional number, category: optional string, source: string }
  Theme: { themeId: string, title: string, category: string, polarity: string, mentionCount: integer }
  Recommendation: { recommendationId: string, action: string, evidence: string, themeId: string }
  TrendPoint: { themeLabel: string, direction: string, deltaPercent: number, computedAt: date-time }
```

## Rate-limit source

The limiter keys on the client address taken from the proxy's forwarded header, and falls back to a signed cookie (`fb_src`) issued on the first visit when the address is shared. The counter store is a small table keyed by that source and the hour bucket, so a restart does not reset the window.

1. The provider Unit owns its spec; a consumer may not edit it.
2. A breaking change requires the owner to announce it and both Units to ship in the same release, because the backend Units deploy together.
3. Additive changes are safe: consumers ignore unknown fields, and no field is removed from a response in the release that stops writing it.
4. The public submission route is owned by U2 for the route and rate limiting and by U1 for the record it creates; neither changes its shape without the other. The public page itself is U5's, and it calls U2's route (C9).
5. `/health` is owned by U1 and its `database_connected` must come from a real query.
6. The per-record export route, its eight columns and its owner-or-admin permission are **U3's**, not U4's — superseded on 2026-11-29 when U3 was built (`u3-team-and-data` code generation, migration 006 and `routes/records.py`) and traced as amendment `C7` there. U4 owns only the six-section PDF and the report CSV, and it neither calls nor re-implements the per-record export. `unit-of-work.md` already gave the per-record export to U3; this note was the stale half.

## Decisions taken in this design

| Contract | Decision | Reason |
|---|---|---|
| C1 | `GET /feedback` pages by offset — `?page=<n>&size=<50>` | at a few thousand records offset is sufficient and needs no cursor bookkeeping |
| C1 | Run progress is learned by polling `GET /feedback/runs/{runId}` every 5 s | the run returns 202 at once; polling avoids streaming infrastructure for a sub-minute run |
| C4 | The PDF is generated on demand at each download | simplest, and the report only ever reflects the last completed run |
| C2 | The rate limit counts the client IP first and falls back to a signed cookie when the address is shared | a whole office behind one address would otherwise consume the limit together |
| — | The API stays unversioned under `/api` for v1 | matches the existing routes; a version segment is added only when a breaking change needs one |

## Remaining open points

| Contract | Question | Blocks |
|---|---|---|
| C1 | Whether the run-status poll also returns a partial-progress percentage or only per-file state | U1, U5 |
| C4 | The exact PDF section typography is left to Functional Design | U4 |
