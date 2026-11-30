# Security Design — u1-walking-slice

**Stage:** NFR Design · **Unit:** U1 · **Date:** 2026-11-29
**Sources:** `nfr-requirements/security-requirements.md`, `functional-design/rules.md` (BR3, BR7), `inception/contract-design/contract-summary.md`

## The single filter

Every workspace-scoped query and write goes through one module, `workspace_scope`, which requires a resolved workspace from the session and appends the filter itself. No route composes its own filter.

```text
resolve_session(request) -> Session | Unauthenticated
scope(session, table)    -> query already filtered by session.workspaceId
scope_user(session, table) -> the user's own rows, for /auth/me and /workspaces
scope_public(slug, table) -> the workspace named in a public URL, for one write
assert_role(session, "owner" | "admin" | "member", action) -> Ok | Forbidden
```

`resolve_session` is the only place a token is read. `scope` is the only place a table is read. A route that calls a table directly is a defect the review must catch, because there is no second fence.

The one unauthenticated write cannot use `scope`, which needs a session. It uses `scope_public(slug, table)`, which resolves the workspace from the URL slug and refuses an unknown one with 404. That is the only other filter entry point, and it exists for exactly one route.

## Resolving the session's workspace

A user may belong to several workspaces, so the session names one: the `X-Workspace-Id` header when present, otherwise the single membership the user has. `resolve_session` refuses a header naming a workspace the user is not a member of, with 403. Two routes are outside the workspace scope and use `scope_user` instead: `GET /auth/me` and `GET /workspaces`, which read the user's own memberships. The rate-limit counter store is keyed by source, not by workspace, and is written only by the public route.

**Decision recorded:** no row-level policy is relied on. That is a deliberate trade — one fence, enforced in one place — recorded in `functional-design-questions.md` and here, because a half-configured policy would read as a fence without being one.

## Masking as the only egress

```text
analyse(record):
  text = mask(record.text, record.customerName)
  payload = { text }                 # nothing else crosses
  call(provider, payload)
```

`mask` replaces emails, phone numbers, @handles, runs of 7+ digits and the customer name. `submitterName`, `submitterEmail` and `submitterAddress` are never read by this function at all — the payload is built from two fields, so a leak requires changing the function rather than forgetting a check.

## Role enforcement

| Action | Owner | Admin | Member |
|---|---|---|---|
| Read dashboard, feedback, report | yes | yes | yes |
| Run analysis | yes | yes | 403 |
| Export records | yes | yes | 403 |
| Manage members | yes | yes | 403 |
| Delete workspace | yes | 403 | 403 |

Enforced by `assert_role` inside the route, not by hiding the control. The UI hides it as well, which is presentation, not security.

## Credentials

- The provider key and the database key are read from the environment at startup and held in the settings object.
- Neither is logged, returned in an error, or exposed to the client.
- A missing provider key refuses analysis runs; it does not stop the process.

## What this design does not do

- No encryption of feedback text at rest beyond what the managed database provides.
- No audit trail of every read; the run record is the audit trail in v1.
- No row-level policy is relied on. The schema's policies remain, but the query filter is the fence — a half-trusted policy would read as protection without being it.
- Input validation posture: every request body is validated against a schema at the boundary, and text fields are length-bounded; a value that fails is refused with the field named.
- Transport: HTTPS only, terminated by the host; no mixed content; CORS restricted to the configured origins.
