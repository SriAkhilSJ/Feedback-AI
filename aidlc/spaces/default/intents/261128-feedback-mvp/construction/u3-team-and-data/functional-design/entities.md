# Entities — u3-team-and-data

**Upstream:** `inception/units-generation/unit-of-work.md` (the U3 definition), `inception/domain-design/components.md` (IdentityAccess, ReportingExport), `inception/requirements-analysis/requirements.md` (FR1.3, FR7.1, FR7.2), `inception/contract-design/contract-summary.md` (C6, C7), `aidlc/spaces/default/memory/project.md`

**Scope decision, made by the person on 2026-11-29:** *no invite in v1.* FR1.3's
invite capability is deferred, so this Unit delivers **workspace deletion** and the
**records CSV export**, and it keeps the membership and role surfaces that already
exist correct without adding a way to create a second member.

The consequence, stated once and plainly: **a v1 workspace has exactly one
membership — its owner.** The role matrix is enforced and tested, but no reachable
flow creates an admin or a member, so the `admin` and `member` branches are exercised
by tests rather than by a person. That is the cost of dropping invites, and it is
recorded in `traceability.json` as a deferred capability rather than hidden.

## Membership — exists, cannot be created by this Unit

U1 created the table and the transactional owner insert. This Unit reads it and
enforces the roles; it adds no way to add a row.

| Attribute | Type | Rule |
|---|---|---|
| `id` | TEXT | `mem-` + 12 hex, generated at creation |
| `workspace_id` | TEXT | the workspace |
| `user_id` | UUID | the signed-in person |
| `role` | TEXT | `owner` · `admin` · `member` |
| `created_at` | TIMESTAMPTZ | when the membership was made |

**Invariant.** Exactly one `owner` per workspace. The owner cannot be demoted or
removed, because a workspace with no owner is one nobody can delete or administer.

## Role — a value, with the capability matrix

| Capability | owner | admin | member |
|---|---|---|---|
| Read dashboards, feedback, reports | yes | yes | yes |
| Export the records CSV | yes | yes | **no** |
| Run analysis | yes | yes | no |
| Change a member's role | yes | yes | no |
| Remove a member | yes | yes | no |
| Delete the workspace | yes | **no** | no |
| Leave the workspace | no (owner stays) | yes | yes |

The matrix lives in one function, `assert_role`, which U1 already wrote; this Unit
calls it rather than re-deciding who may do what.

## RecordsExport — a computed document, never stored

| Attribute | Type | Source |
|---|---|---|
| filename | string | `<workspace-slug>-records-<YYYY-MM-DD>.csv` |
| media type | string | `text/csv; charset=utf-8` |
| columns | 8 | fixed, in this order |

The eight columns, in order:

```
id, text, submitted_at, rating, customer_name, source, category, sentiment
```

| Column | Why it is there | Its absence |
|---|---|---|
| `id` | a person can point at a row | never empty |
| `text` | the feedback itself | never empty for a record this product wrote; a legacy row with a NULL text column is exported with an empty cell rather than dropped (review-01 R-14) |
| `submitted_at` | when it was said | falls back to the import time, as ingestion already does; a legacy row can be empty |
| `rating` | the customer's own score, when the source had one | empty |
| `customer_name` | who said it, when known | empty |
| `source` | `csv` or `public` — where it came from | `csv` for a legacy row, which is where every pre-U2 record came from |
| `category` | the model's category for the record | empty when the record has no analysis in the last completed run |
| `sentiment` | the model's sentiment | empty for the same reason |

The last two are the reason FR7.1 exists: an export without them is a copy of the
input file, not an export of the analysis.

**Neutralisation.** A value that a spreadsheet would execute is prefixed with `'` on
export. Only two exported cells can carry one, because the email is not a column:
`text` and `customer_name` (review-01 R-09). U2 already neutralises `name` and
`email` at intake for the public door; this rule covers what arrives by CSV import,
where nothing neutralised it, and it is idempotent — a value already starting with
`'` is left alone so a second export cannot stack quotes.

## WorkspaceDeletion — a command, not an entity

| Field | Rule |
|---|---|
| confirmation | the caller sends the workspace's **slug** back, verbatim |
| effect | one row deleted; every child follows by `ON DELETE CASCADE` |
| answer | `204`, no body |

C6 already settled the mechanism: the cascade is the deletion, no event is emitted,
and no consumer edge is added. The confirmation is the only thing this Unit adds,
and it exists so that a mis-click cannot delete a workspace.

## Relationships

```mermaid
erDiagram
    workspaces ||--o{ memberships : "has"
    workspaces ||--o{ feedback_records : "cascades"
```

A text ER diagram: `workspaces` owns `memberships`, and every other table — records,
runs, analyses, themes, mentions, recommendations, trends, and U2's submission
events — references it with `ON DELETE CASCADE` or `SET NULL`, so one delete is the
whole deletion.

## What this Unit deliberately does not create

- **An invitation, a pending member, or an email sender.** Deferred by the person;
  there is no mailer in the stack and no invitation row in the schema.
- **A stored export.** The CSV is composed per request and streamed; nothing is kept.
- **An event or a queue for deletion.** C6 supersedes the `WorkspaceDeleted` event
  language: the cascade is the mechanism.
