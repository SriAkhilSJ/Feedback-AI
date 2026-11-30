# Security Design — u3-team-and-data

Requirements: NFR11.6–NFR11.17 (`../nfr-requirements/security-requirements.md`).

Two capabilities, one shared fence: the session resolver decides the workspace, and
nothing in this Unit queries a table without that workspace in the predicate.

## Trust boundary

```mermaid
flowchart LR
    U[Signed-in person] -->|bearer token| S[resolve_session]
    S -->|Session: workspace_id, user_id, role| R{assert_role}
    R -->|owner/admin| E[Export]
    R -->|owner| D[Delete]
    R -->|member| X[403]
    E --> Q[(workspace-scoped reads)]
    D --> Q2[(one DELETE by id + workspace)]
```

Text fallback: the token resolves to a session carrying the workspace, the user and
the role; the route checks the role; the export reads only that workspace's rows;
the delete removes only that workspace's row.

## Who may do what, and where it is decided

| Operation | Owner | Admin | Member | Decided by |
|---|---|---|---|---|
| Export records | ✅ | ✅ | 403 | `assert_role(session, ("owner", "admin"), "export records")` |
| Delete workspace | ✅ | 403 | 403 | `assert_role(session, ("owner",), "delete workspace")` |
| List members | ✅ | ✅ | ✅ | the session resolver alone |
| Change a role / remove a member | ✅ | ✅ | 403 | `assert_role` **plus** the owner-target check |
| Leave | — | ✅ | ✅ | the owner-target check |

`assert_role` tests the caller's role. It does **not** know that the owner is
undemotable, so that check is written beside it rather than assumed (review-01 R-11
of the functional design): read the target membership first, and if its role is
`owner`, refuse before anything is written.

## A 404 that is not a 403

A membership or workspace outside the caller's workspace answers **404**, never 403
(BR10.5, BR7.3). The reason is not politeness: a 403 would tell a stranger that the
id exists somewhere. The lookup is scoped first, so the row is invisible and the
refusal is indistinguishable from a missing one.

## The CSV, and the formula it must not carry

| Cell | Neutralised | Why |
|---|---|---|
| `text` | yes, on export | the customer wrote it; a leading `=` executes in a spreadsheet |
| `customer_name` | yes, on export | same |
| everything else | not needed | ids, dates, ratings, categories and sentiment cannot begin with a formula character |

The neutraliser lives in `core/csv_safety.py` and is **idempotent**: a value already
beginning with `'` is left alone, so a second export cannot stack quotes. It is one
function because U5 renders the same text and must apply the same rule; two copies
would drift.

**Quoting** is `csv.writer`'s job, not the neutraliser's: a value containing a comma,
a quote or a newline is quoted and its inner quotes doubled. The neutraliser runs
first, on the raw value, so a quoted field still begins with `'` rather than with `"`.

**Encoding**: UTF-8 with a byte-order mark, so Excel on Windows reads accents
correctly. The BOM is written once, before the header row, and only if the response
is not a resumed range.

## The delete, and what an attacker cannot do with it

| Control | Mechanism |
|---|---|
| Only the owner | `assert_role(session, ("owner",), ...)` before the row is loaded |
| A mis-click cannot delete | `?confirm=<slug>` must equal the workspace's slug exactly; a mismatch is 400 with `field: confirm` |
| Another workspace cannot be deleted | **`<path id> != session.workspace_id` answers 404 before anything is loaded** (review-01 R-01). `public.workspaces` has no `workspace_id` column — the row's primary key *is* the workspace — so the fence is a Python comparison, not a second predicate. Once it passes, the delete is `id = <path id>`, which is the only row that can match |
| The confirmation is not logged | the route logs the workspace id and the role, never the query string; `redact()` runs on any cause it writes |
| A retry is safe | a second attempt finds nothing to delete and is refused (403 `create_workspace` after the cascade; 404 only while the caller still belongs to a workspace that is gone, BR10.11 amended); it cannot delete twice because the first attempt removed the key |

**Order, because it is the whole control:** resolve the session → `assert_role(owner)` → compare the path id with `session.workspace_id` (404 on a mismatch) → load the row (404 if gone) → compare `confirm` with its slug (400 on a mismatch) → delete by primary key.

Nothing is loaded before the id comparison passes, so a foreign id cannot make this route answer 400-versus-404 on the strength of another workspace's slug.

**Why a query parameter and not a body.** `DELETE` with a body is dropped by several
proxies and by `httpx`'s own defaults. A confirmation that silently disappears turns
"type the name to confirm" into "delete on one click", which is the failure the
confirmation exists to prevent.

## What this Unit never does

- It never reads `analysis_results` without the workspace predicate and the run id.
- It never writes a record, an analysis or a theme; it writes `memberships` and
  deletes `workspaces`.
- It never logs a record's text, a customer's name or an email.
- It never returns a stack trace or a raw exception message; the envelope is U1's.

## Sources

- NFR11.6–NFR11.17, and the functional design's BR10.1–BR10.11.
- C6 for the cascade; C7 for the routes.
- `backend/app/core/session.py` (`assert_role`), `core/scope.py`, `core/errors.py`.
