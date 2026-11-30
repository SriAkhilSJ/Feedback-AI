# Logical Components — u3-team-and-data

Requirements: NFR11.1–NFR11.46 collectively; each row names the one it serves.

Five components, all in one route module plus one shared helper. The split is by
decision, not by layer.

```mermaid
flowchart TB
    R1[RecordsExportRoute] --> S[SessionFence]
    R2[WorkspaceDeleteRoute] --> S
    R3[MembersRoute] --> S
    S --> A[RoleGate<br/>assert_role + owner-target check]
    A --> X[ExportStreamer<br/>keyset pages, 8 columns]
    A --> D[DeleteCommand<br/>confirm, one row]
    A --> M[MembershipService<br/>role change, remove, leave]
    X --> C[csv_safety.neutralise]
```

Text fallback: three routes share one session fence; the role gate decides; the
export streams, the delete removes one row, the membership service edits rows.

| Component | Owns | Serves | Must never |
|---|---|---|---|
| `RecordsExportRoute` | `GET /api/records/export`; the response headers and the filename | NFR11.1, NFR11.6 | read without the workspace predicate; return JSON |

**Ownership amendment, recorded because two units were told to own this path**
(review-01 R-02). `C7` note 6 in `inception/contract-design/contract-summary.md`
says the per-record export and its contract are **U4's**, and `unit-of-work.md` gives
the same capability to **U3**. Both cannot be true: two handlers for one path in one
FastAPI app shadow each other silently, and only one would run its permission check.

**This Unit owns `GET /api/records/export`**, because `unit-of-work.md` is the
ownership document and it assigns the eight-column per-record CSV to U3 while
assigning U4 the *report* CSV. `C7` note 6 is superseded and must be amended before
either unit is built. U4's spec already distinguishes its own file from this one.
| `WorkspaceDeleteRoute` | `DELETE /api/workspaces/{id}?confirm=`; the 204 and the 400 | NFR11.9, NFR11.24 | delete by id alone; accept a body as the confirmation |
| `MembersRoute` | list, role change, remove, leave | NFR11.6 | let a caller edit a membership in another workspace |
| `SessionFence` + `RoleGate` | resolving the session, and the one place a role is tested | NFR11.6, NFR11.7 | be bypassed by a route calling a service directly |
| `ExportStreamer` | keyset paging by `id ASC`, the analysis read per page, the eight columns | NFR11.1–NFR11.4 | hold the file; continue past a short page |
| `DeleteCommand` | the confirmation comparison and the one-row delete | NFR11.9, NFR11.10 | cascade by hand — the foreign keys do it |
| `csv_safety.neutralise` | the formula-leader rule, idempotently | NFR11.11 | be duplicated in a second module |

## Why these are separate

`SessionFence` is a component because every route must pass through one place: if a
route resolves its own session, the workspace predicate becomes a habit instead of a
fence.

`ExportStreamer` and `RecordsExportRoute` are separate because the streaming loop is
the only part that can lose a row, and it is easier to test alone against a seeded
table than through HTTP.

`csv_safety` is a module, not a method, because **U5 renders the same text**. One
function, two callers, one rule.

## What this Unit does not own

| Need | Owner |
|---|---|
| The `records` read and the "last completed run" rule | U1 (`dashboard`, `feedback`) — this Unit calls them |
| The error envelope and the status vocabulary | U1 (`core/errors.py`) |
| The cascade and the foreign keys | the schema (C6) |
| The buttons that call these routes | U5 |
