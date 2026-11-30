# Business Rules — u3-team-and-data

BR10 covers membership administration, the records export and workspace deletion. It
continues U1's BR1–BR8 and U2's BR9.

**Scope, set by the person on 2026-11-29:** no invite in v1. BR10.1–BR10.5 therefore
govern memberships that *exist*; nothing in this Unit creates one.

```yaml
rules:
  - id: BR10.1
    statement: Exactly one owner per workspace, and the owner is neither demoted nor removed.
    category: constraint
    applies_to: Membership
    trigger: A role change or a removal
    logic: IF the target is the owner THEN refuse with a visible error; ELSE apply
    violation: a workspace always has one person who can administer and delete it
    source: FR1.3, contract C7

  - id: BR10.2
    statement: An owner or an admin manages members; a member does not.
    category: policy
    applies_to: Membership
    trigger: A role change or a removal
    logic: IF the caller's role is owner or admin THEN allow (subject to BR10.1); ELSE refuse 403
    violation: a member never changes who else belongs
    source: FR1.3

  - id: BR10.3
    statement: A person may leave a workspace they did not own.
    category: policy
    applies_to: Membership
    trigger: A member removes their own membership
    logic: IF the caller is not the owner THEN delete their membership; ELSE refuse
    violation: nobody is trapped in a workspace, and the owner cannot strand it
    source: FR1.3

  - id: BR10.4
    statement: A role change is limited to admin and member.
    category: validation
    applies_to: Membership
    trigger: A role change
    logic: IF the new role is admin or member THEN apply; ELSE refuse 400 naming the field
    violation: ownership moves only by creating a workspace, never by a role edit
    source: FR1.3

  - id: BR10.5
    statement: A membership outside the caller's workspace does not exist.
    category: constraint
    applies_to: Membership
    trigger: Any membership read or write
    logic: IF the membership belongs to another workspace THEN answer 404, never 403
    violation: the endpoint is not a directory of other businesses
    source: FR1.4, BR7.3

  - id: BR10.6
    statement: An owner or an admin exports the records; a member is refused.
    category: policy
    applies_to: RecordsExport
    trigger: An export request
    logic: IF the caller's role is owner or admin THEN stream the CSV; ELSE refuse 403 with a message naming the role
    violation: a member never takes the workspace's data out
    source: FR7.1

  - id: BR10.7
    statement: The export has eight columns in a fixed order, and the analysis columns may be empty.
    category: calculation
    applies_to: RecordsExport
    trigger: An export request
    logic: ALWAYS write id, text, submitted_at, rating, customer_name, source, category, sentiment in that order; leave category and sentiment empty when the record has no analysis for the last completed run
    violation: the file opens in a spreadsheet with a stable shape
    source: FR7.1

  - id: BR10.8
    statement: An exported value that a spreadsheet would execute is neutralised.
    category: constraint
    applies_to: RecordsExport
    trigger: A cell is written
    logic: IF an exported text or customer_name cell begins with =, +, -, @, a tab or CR THEN prefix it with a single quote, unless it already begins with one
    violation: opening the file never runs anything the customer wrote
    source: FR7.1, D5

  - id: BR10.9
    statement: Only an owner deletes the workspace, and the confirmation must name it.
    category: policy
    applies_to: WorkspaceDeletion
    trigger: A delete request
    logic: IF the caller's role is owner AND the confirm query parameter equals the workspace's slug THEN delete and answer 204; ELSE answer 403 for a non-owner and 400 with field confirmation for a mismatch
    violation: a mis-click cannot delete a workspace, and an admin cannot end the business
    source: FR7.2, C6

  - id: BR10.10
    statement: Deletion is one row and the cascade is the rest.
    category: calculation
    applies_to: WorkspaceDeletion
    trigger: An approved deletion
    logic: DELETE the workspace row; every child follows by ON DELETE CASCADE or is detached by SET NULL; emit no event and run no compensating delete
    violation: no half-deleted workspace, and nothing left orphaned
    source: FR7.2, C6

  - id: BR10.11
    statement: A deletion is not confirmed twice, and its second attempt finds nothing to delete.
    category: policy
    applies_to: WorkspaceDeletion
    trigger: A delete request for a workspace that is gone
    logic: IF the workspace no longer exists THEN refuse — 404 for a workspace the caller still belongs to but that is already gone, and, after the cascade, the ordinary 403 `create_workspace` because the caller is no longer a member of anything
    violation: a repeated request does not resurrect or re-report the deletion
    source: BR7.3
```

## Rules summary

| Group | Rules | Covers |
|---|---|---|
| Ownership | BR10.1, BR10.4 | FR1.3 |
| Roles | BR10.2, BR10.3 | FR1.3 |
| Tenancy | BR10.5 | FR1.4 |
| Export | BR10.6, BR10.7, BR10.8 | FR7.1 |
| Deletion | BR10.9, BR10.10, BR10.11 | FR7.2 |

## Order of enforcement

1. Resolve the session and the workspace (U1's `resolve_session`).
2. Check the role (BR10.2, BR10.6, BR10.9) — 403 names the role the caller has.
3. Resolve the target membership or the workspace (BR10.5, BR10.11) — 404, never 403.
4. Apply the rule (BR10.1, BR10.4, BR10.7).
5. Answer: the CSV stream, `204`, or the error envelope.

## What is borrowed, not restated

| Rule | Owner | How this Unit uses it |
|---|---|---|
| BR7.2 role refusal | U1 | `assert_role`, called rather than re-decided |
| BR7.3 a foreign row is 404, never 403 | U1 | The membership and workspace lookups |
| BR7.6 every read is workspace-scoped | U1 | `core/scope.py`; this Unit adds no unscoped query |
| C6 the cascade is the deletion | contract design | BR10.10 |
| D5 CSV formula neutralisation | U2's review | BR10.8, the export half |

## The deferral this Unit carries

**Invites are out of v1** (the person's decision, 2026-11-29). FR1.3's "an owner can
invite team members and assign each an admin or member role" is therefore **not
delivered**, and the consequence is visible: every v1 workspace has one member, its
owner. The role matrix and BR10.1–BR10.5 are still enforced and tested, because a
second membership can exist from a future invite or a direct insert — but no reachable
flow creates one today. `traceability.json` marks FR1.3 `Deferred (partial)` rather
than `OK`, so the record does not claim a capability the product lacks.
