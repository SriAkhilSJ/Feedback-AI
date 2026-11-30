# Reliability Design — u3-team-and-data

Requirements: NFR11.24–NFR11.31 (`../nfr-requirements/reliability-requirements.md`).

## The export can fail in exactly three ways

| Failure | What the caller sees | What the file contains |
|---|---|---|
| The role check refuses | `403` before a byte is written | nothing — no partial file |
| The first page read fails | `503` in the envelope | nothing |
| A later page read fails | the connection is closed mid-stream | a truncated file, and the browser reports a failed download |

The third is the only genuinely bad outcome, and it is handled by ordering rather
than by hope: the run id is read **once**, before the first page, so a run finishing
mid-export cannot make half the file describe a different run. What remains is a
transport failure, and a truncated `Content-Disposition: attachment` download is
something every browser reports as incomplete.

**No retry inside the stream.** A retry would append a second copy of a page after
some pages have already been sent; the caller re-requests the export instead.

## The delete can fail in exactly two ways

| Failure | What the caller sees | The database |
|---|---|---|
| The row is gone before the delete | `404` | unchanged |
| The delete statement fails | `503` | unchanged — one statement is one transaction |

A cascade cannot half-apply: Postgres runs the delete and its cascades in one
transaction. If it fails, nothing is removed, and the workspace is exactly as it was.

**A second attempt is not an error state.** It is refused, and that is the correct
answer: the thing the caller wants gone is gone. Because the membership cascades with the
workspace, the ordinary refusal is the shared `403 create_workspace` ("this account does
not belong to a workspace yet"); a `404` remains for the narrow case of a workspace row
that is gone while the caller still belongs to one. The log line says `outcome=absent` so
an operator can tell a double-click from a bug (BR10.11, amended).

## The membership writes

| Operation | Transaction | On failure |
|---|---|---|
| Change a role | one `UPDATE` by id and workspace | 503, nothing changed |
| Remove a member | one `DELETE` by id and workspace | 503, nothing changed |
| Leave | the same delete, with the caller as the target | 503, still a member |

## Degradation order

1. No session → `401`, before any read.
2. A role that may not do this → `403`, before any read.
3. A row outside the workspace → `404`, after a scoped read that finds nothing.
4. A database failure → `503`, nothing written.

Each step refuses earlier and cheaper than the next.

## What this Unit promises about the file

| Promise | How |
|---|---|
| Two exports of an unchanged workspace are byte-identical except the filename date | the run id is read once, the order is total (`id ASC`), and nothing in the file depends on wall-clock time |
| Every record appears exactly once | the cursor is the primary key, so a page boundary cannot skip or repeat |
| The header row is always present | it is written before the first page, even when there are no records |
| A record with no analysis leaves two empty cells | the analysis read is filtered to the run id; absence is empty, never a guessed category |

## Configuration and dependencies

The export needs nothing new in the environment: no queue, no bucket, no secret. Its
only dependency is the database, and its only tunable is the 200-row page, which is a
module constant — a page size is not deployment policy.
