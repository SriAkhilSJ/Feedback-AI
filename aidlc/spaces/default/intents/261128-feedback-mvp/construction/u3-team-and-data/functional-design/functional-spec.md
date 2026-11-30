# Functional Specification — u3-team-and-data

**Upstream:** `functional-design/entities.md`, `functional-design/rules.md`, `inception/contract-design/contract-summary.md` (C6, C7), `inception/requirements-analysis/requirements.md` (FR1.3, FR1.4, FR7.1, FR7.2), `inception/units-generation/unit-of-work.md`

Two capabilities ship in this Unit — **the records CSV** and **workspace deletion** —
plus the membership surfaces that already exist. Invites are deferred by the person's
decision of 2026-11-29, so nothing here creates a member.

## Scope

| In | Out |
|---|---|
| The records CSV, eight columns, owner or admin | Invitations, pending members, email — deferred |
| Workspace deletion, owner only, confirmed by slug | A general audit log of deletions |
| Member reads, role change, removal, leave — enforced and tested | Creating a second member |
| The role matrix on every one of the above | Anything U1 or U2 already owns |

## WF7 — export the records

**Trigger.** An owner or admin presses Export on the feedback screen.

**Postconditions.** The browser receives a CSV of every record in the workspace,
with the analysis columns filled from the **last completed run** where they exist.

**"The last completed run" is defined once, here.** A run counts only when its
state is exactly `completed` — not `completed_no_usable_records`, and not a run
still reading or analysing. This is the same rule `dashboard.last_completed_run`
already applies, and this Unit reads through that service rather than writing a
second query for the same thing (review-01 R-01, R-06). The export therefore
cannot disagree with the dashboard about which run it is describing.

```mermaid
sequenceDiagram
    participant P as Person (owner/admin)
    participant A as API
    participant DB as Database

    P->>A: GET /api/records/export
    A->>A: resolve session + workspace (U1)
    A->>A: assert_role(owner, admin) -> 403 for a member
    A->>DB: the workspace's records, keyset-paged (U1's read, not a second one)
    A->>DB: dashboard_service.last_completed_run, then its analysis per record
    A->>A: write 8 columns, neutralise formula leaders
    A-->>P: text/csv stream
```

Text fallback: the API resolves the session and workspace, refuses a member, reads
the workspace's records through U1's existing read, takes the last completed run
from the dashboard service, writes the eight columns in order with formula-leading
values neutralised, and streams the file.

**Rules.** BR10.6 (role), BR10.7 (columns), BR10.8 (neutralisation).

**The eight columns**, in this order, always:

```
id, text, submitted_at, rating, customer_name, source, category, sentiment
```

`category` and `sentiment` come from the last **completed** run. A record with no
analysis for that run leaves both empty rather than guessing — the export never
invents a category.

**Shape.** `text/csv; charset=utf-8`, `Content-Disposition: attachment;
filename="<slug>-records-<date>.csv"`, UTF-8 with a BOM so Excel reads accents
correctly. A header row is always present, even when there are no records.

**Failure paths.**

| Condition | Answer |
|---|---|
| No session | 401 |
| A member | 403, message naming the role |
| No records | 200, header row only |

## WF8 — delete the workspace

**Trigger.** An owner types the workspace's slug into a confirmation field and confirms.

**Preconditions.** The caller is the owner. The confirmation matches the slug.

**Postconditions.** The workspace row is gone; every table that references it is
emptied by the cascade C6 declares. `reports` is **not** among them, because no
report is persisted in v1 (U4 composes a document per request), so there is nothing
of that name to delete (review-01 R-05).

```mermaid
sequenceDiagram
    participant O as Owner
    participant A as API
    participant DB as Database

    O->>A: DELETE /api/workspaces/{id}?confirm=<slug>
    A->>A: resolve session; assert owner -> 403 for admin or member
    A->>DB: load the workspace (404 if gone)
    A->>A: confirm equals the slug? -> 400 if not
    A->>DB: DELETE the workspace row (one statement; the route already exists)
    DB-->>DB: every child cascades
    A-->>O: 204
```

Text fallback: the API checks the caller is the owner, loads the workspace, compares
the `confirm` query parameter to its slug, deletes the row with the delete the route
already performs, and answers 204; the children follow by the foreign keys C6
declares.

**The confirmation is a query parameter, not a JSON body** (review-01 R-04): a
`DELETE` with a body is dropped by several proxies and by `httpx`'s default, and a
confirmation that silently disappears is worse than none. `?confirm=<slug>` travels
where a `DELETE` is understood to carry nothing.

**This Unit adds no second delete.** `routes/workspaces.py` already deletes the row;
what changes is that it now requires the owner **and** the confirmation
(review-01 R-03).

**Rules.** BR10.9 (owner + confirmation), BR10.10 (one row, cascade), BR10.11 (a
second attempt finds nothing left to delete — after the cascade the caller belongs to no
workspace, so it answers the ordinary `403 create_workspace`; see BR10.11's corrected
wording in `rules.md`).

**Failure paths.**

| Condition | Answer | What the person sees |
|---|---|---|
| An admin calls it | 403, naming the role | "Only the owner can delete this workspace." |
| A member calls it | 403 | the same |
| The confirmation does not match | 400, field `confirmation` | "Type the workspace name exactly to confirm." |
| The workspace is already gone | 403 `create_workspace`, or 404 while the caller still belongs to a workspace that is gone | "This account does not belong to a workspace yet. Create one first." |

**What deletion does not do:** it emits no event and runs no compensating delete
(C6). It does not delete the person's Supabase auth account.

## WF9 — manage a membership (built by this Unit, unreachable in v1)

**These routes do not exist yet** (review-01 R-07). `backend/app/routes/` holds auth,
workspaces, feedback, dashboard and public; nothing serves memberships. This Unit
builds them, and the fact that v1 cannot create a second member is a consequence of
the invite deferral, not a reason to leave the surface missing.

| Route | Rule | Refusal |
|---|---|---|
| `GET /api/workspaces/{id}/members` | any role reads its own workspace | 404 for a foreign workspace |
| `PATCH /api/workspaces/{id}/members/{memberId}` | owner or admin; target not the owner; new role `admin` or `member` | 403 (role), 400 (field), **403 with a message** when the target is the owner (review-01 R-12 — one status, not two) |
| `DELETE /api/workspaces/{id}/members/{memberId}` | owner or admin; target not the owner | 403, 404 for a foreign membership |
| `DELETE /api/workspaces/{id}/members/me` | a non-owner removes their own row | 403 for the owner |

**The role matrix is not `assert_role`'s.** `assert_role` tests the caller's role
against a tuple; it does not know that the owner is undemotable. This Unit adds that
check beside it (review-01 R-11) and says so rather than claiming the function
already had it.

## Data this Unit touches

**No second read path** (review-01 R-01, review-02 R-01). The export reads through
U1's existing services: `dashboard.last_completed_run` for which run it is, and the
records read the feedback route already performs. This table lists the tables those
services touch, not queries this Unit writes.

| Table | Read | Written |
|---|---|---|
| `workspaces` | yes — through `resolve_session` and the owner check | **deleted**, by the delete route that already exists |
| `memberships` | yes — through the session resolver | role changed, row deleted (WF9's routes, built here) |
| `feedback_records` | yes — through U1's records read | never |
| `analysis_results` | yes — through `dashboard`'s last-completed-run read | never |
| `import_runs` | yes — through `dashboard.last_completed_run` | never |
| everything else | no | cascaded by the delete |

## Acceptance scenarios

| ID | Given | When | Then |
|---|---|---|---|
| AC1.2.3 (API half) | a signed-in member | they read the member list, or try to change a role or remove someone | the list is readable and read-only; the writes are 403 |
| FR1.3 / BR10.1 (no AC of its own) | a workspace whose owner is addressed | a role change, a removal, or the owner leaving | 403, and the owner's row is untouched |
| AC4.2.3 | a membership in another workspace | it is addressed | 404, never 403 |
| AC1.6.1 | an owner or an admin exports | the file arrives | eight columns in order, category and sentiment from the last completed run |
| AC1.6.1 (member half) | a member exports | the request is answered | 403 naming the role |
| AC1.6.1 (formula half) | a record carrying `=SUM(A1)` | the CSV is opened in a spreadsheet | it appears as text, not a formula |
| AC1.6.2 | an owner confirms with the slug | the delete is answered | 204, and the workspace is gone with its records |
| AC1.6.4 | an admin calls delete | it is answered | 403; the workspace still exists |
| AC1.6.2 (bad confirmation) | an owner sends the wrong confirmation | it is answered | 400, field `confirmation`; nothing is deleted |
| AC1.6.3 | a member looks for export or delete | the UI is read | neither is offered, and the API refuses both |

These are the four real criteria under `US1.6`. Two corrections stand behind this
table. `X1`: an earlier revision cited `AC7.1.x`/`AC7.2.x`, which do not exist.
`X2`: a later revision cited `AC1.3.1–1.3.9` for the role matrix and `AC1.4.4` for
tenancy — both wrong, and both caught while writing `traceability.json`. `AC1.3.x`
is US1.3, the folder run; `AC1.4.4` is the no-date dedupe rule. The role matrix's
only real criteria are `AC1.2.3` (a member's team screen is read-only) and the
deferred invite pair `AC1.2.1`/`AC1.2.2`; tenancy's is `AC4.2.3`. `BR10.1` — the
owner cannot be demoted, removed or left behind — descends from `FR1.3` and has no
acceptance criterion of its own, which this table says rather than inventing one.

## Open questions carried into NFR Requirements

1. **The export's size.** A workspace with 50,000 records produces a file large enough
   to matter on a 512 MB instance. Streaming is assumed; whether it must be streamed
   row-by-row or buffered is the NFR stage's decision.
2. **Deleting the last workspace.** A signed-in person with no workspace lands on the
   empty state; whether the UI offers "create one" there is U5's, and this Unit only
   guarantees that the API refuses the next delete — `403 create_workspace`, because the
   membership cascaded with the workspace (BR10.11, amended).
