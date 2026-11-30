# Reliability Requirements — u3-team-and-data

**Upstream:** `functional-design/functional-spec.md` (WF7, WF8, Failure paths),
`functional-design/rules.md` (BR10.9, BR10.10, BR10.11),
`functional-design/entities.md` (WorkspaceDeletion, RecordsExport),
`inception/requirements-analysis/requirements.md` (NFR3, NFR6, NFR7),
`inception/contract-design/contract-summary.md` (C6).

Deletion is the only irreversible thing the product does. Everything in this file
exists to make one sentence true: **either the workspace and all of its rows are gone,
or nothing happened at all** — and to make sure the person is never told the wrong one
of those.

| ID | Requirement | Target | Failure it prevents |
|---|---|---|---|
| NFR-RL1 | Deletion is one statement, and the cascade is that statement | Exactly one `DELETE FROM workspaces WHERE id = $1`. Postgres runs the referential-integrity triggers inside the same statement's implicit transaction, so either the workspace and all nine dependent relations are gone or none of them is. There is no application-side multi-step delete, no per-table delete loop, no compensating delete and no `WorkspaceDeleted` event (C6, BR10.10) | The half-deleted workspace: records gone, runs still naming a workspace that no longer exists, or a theme orphaned because the loop died on table five of nine |
| NFR-RL2 | A failed delete leaves the workspace exactly as it was, and says so | A database failure answers `503` `database_unavailable` in the shared envelope (`{detail: {code, message, field}}`, `backend/app/core/errors.py:69-74`); the workspace, its memberships and its records are untouched; the message names no row. `500` remains only for the genuinely unexpected, through the existing handler (`backend/app/core/errors.py:114-128`) | A person who is told "deleted" and finds their workspace still there, or one who is told nothing at all and retries a delete that already half-ran |
| NFR-RL3 | `204` is never sent before the commit, and a lost response is never reported as "still there" | The route answers `204` only after the database call returns success. If the connection dies after the commit, the retry is refused — `403 create_workspace` once the membership has cascaded with the workspace, or `404` in the narrow case where the caller still belongs to a workspace that is gone (BR10.11, amended) — and never `204` again, and never a `5xx` that implies the workspace survived | The two lies: "done" for work that rolled back, and "failed, nothing changed" for work that committed |
| NFR-RL4 | The `404` comes from the pre-read the confirmation needs, never from what the `DELETE` returns | The route loads the workspace by id inside the session (`404` if absent), compares `confirmation` to its `slug`, then deletes and answers `204`. It does not infer existence from `response.data` | **A live defect in today's route.** `delete_workspace` (`backend/app/routes/workspaces.py:123-133`) answers `404` when the delete returns no rows, and `postgrest-py` returns rows only because `ReturnMethod.representation` is the **default** for `.delete()` (`backend/venv/Lib/site-packages/postgrest/_sync/request_builder.py:448-465`, version 2.33.0 as installed). Two things make that reachable today: `RetryingClient` re-sends a transport-failed request up to three times (`backend/app/core/db_retry.py:27-47`), so a reset *after* the server committed produces a second attempt that deletes nothing and returns no rows; and `backend/requirements.txt` pins `supabase>=2.3.0` with no upper bound, so an upgrade may change the default. Either path reports a successful delete as "not found" |
| NFR-RL5 | The export never invents data | A record with no analysis row for the pinned run writes **empty** `category` and `sentiment` (BR10.7). No default category, no `neutral` fallback, no interpolated row. A record that cannot be read is a failed export, not a missing row | A file that looks complete and quietly omits a customer, or attributes a sentiment nobody measured — the failure `entities.md` guards with "the export never invents a category" |
| NFR-RL6 | Two exports of an unchanged workspace are identical | The last completed run id is read **once**, before the first page, and every analysis lookup is filtered to it, so a run finishing mid-export cannot change half the file. Ordering is total — `id ASC` — so no record is written twice or skipped across a page boundary. The only difference between two exports is the date in the filename | A file whose rows come from two different runs, and a row lost at a page boundary because two records share a `submitted_at` and the sort had no tie-break |
| NFR-RL7 | A truncated stream is a failed download, not a short file | The page loop ends on an **empty** page, never a short one; an exception mid-stream closes the response instead of skipping the page; no end-marker row, no trailer and no `Content-Length` are written, so the browser marks an interrupted transfer as failed | A 38,000-row file presented as a 50,000-row workspace's complete export. A silent truncation is worse than a visible failure, because it is invisible |
| NFR-RL8 | Nothing about an export or a deletion is persisted by this Unit | No stored file, no `exports` table, no tombstone, no scheduled job. `last_completed_run` and the records are read; the delete is one row. The free instance may sleep at any moment and leaves nothing half-written behind | A row that outlives its purpose, and a cleanup job on a free tier that has no scheduler — the same reasoning that keeps U2's expiry inside its request (NFR10.25) |

## What a failed delete leaves behind

Nothing. That is the whole of it, and it is worth being precise about why, because
"nothing" has three separate mechanisms:

1. **The statement is the transaction.** PostgREST sends one `DELETE`; Postgres executes
   it with its triggers as one statement, and a statement is atomic. There is no window
   in which the workspace row is gone and its records are not, because there is no
   second statement to be between.
2. **The failure is before or after, never during.** A transport failure retried by
   `RetryingClient` either reaches PostgREST (which commits or refuses as a whole) or
   does not. A refusal — a lock timeout, a dead connection, a `5xx` — rolls the
   statement back, and the workspace is exactly as it was, including its memberships.
3. **The application holds no state to lose.** No in-memory list of rows to delete, no
   progress marker, no job. `_live_workers` in `services/runs.py` is the only
   process-local table of in-flight work in this codebase, and this Unit does not touch
   it.

Then the honest exception, in the same table shape the rest of this record uses:

| What survives a delete | Why | Where it is bounded |
|---|---|---|
| `public_submission_events` rows for that workspace, with `workspace_id` set to `NULL` | U2's deliberate choice: `ON DELETE SET NULL`, "deleting a workspace must not hand its callers their slots back" (`backend/database/migrations/005_public_form.sql:20-29`) | U2's global sweep removes every row older than one hour on the next request anywhere (NFR10.22). The residual is up to one hour plus the idle gap of a sleeping instance. **The row carries no record text** — `caller_hash`, an outcome, `accepted_at`, and a `message_key` that is an md5 of the message's normalised text, so a fingerprint of what a customer wrote outlives the workspace by at most that window. Stated rather than smoothed over |

So: the workspace, its memberships, records, runs, per-file results, analyses, themes,
mentions, recommendations and trends are gone with the statement — **nine relations,
one commit** — and the tenth is a metering row that carries no text and expires.

## What this Unit does not promise

- **A delete during someone else's export.** The export's next page comes back empty and
  the download fails. That is the correct outcome: the person who pressed delete asked
  for the data to stop existing.
- **A delete during another person's session.** Their next request resolves no workspace
  and answers the session's own refusal (`backend/app/core/session.py:103-108`); where
  the SPA sends them after that is U5's surface, and `functional-spec.md` > Open
  questions 2 records it as such.
- **Exactly-once delivery of `204`.** If the response is lost, the retry is refused —
  `403 create_workspace` once the membership has cascaded, `404` while the caller still
  belongs to a workspace that is gone (BR10.11, amended). Delivering a receipt for an
  idempotent command twice is not worth a second endpoint.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR11.24 | NFR-RL1 |
| NFR11.25 | NFR-RL2 |
| NFR11.26 | NFR-RL3 |
| NFR11.27 | NFR-RL4 |
| NFR11.28 | NFR-RL5 |
| NFR11.29 | NFR-RL6 |
| NFR11.30 | NFR-RL7 |
| NFR11.31 | NFR-RL8 |

## Sources

- C6 (one transaction, cascade, no event, no consumer edge) from
  `inception/contract-design/contract-summary.md`.
- BR10.9–BR10.11 from `functional-design/rules.md`; the failure paths and the empty
  `category`/`sentiment` rule from `functional-design/functional-spec.md` (WF7, WF8) and
  `entities.md` > RecordsExport.
- Today's delete route at `backend/app/routes/workspaces.py:108-133`; the retry wrapper
  at `backend/app/core/db_retry.py:27-47`; `postgrest-py`'s `returning` default at
  `backend/venv/Lib/site-packages/postgrest/_sync/request_builder.py:448-465`;
  `supabase>=2.3.0` from `backend/requirements.txt`.
- `ON DELETE SET NULL` on the metering ledger at
  `backend/database/migrations/005_public_form.sql:20-29`, and U2's global sweep as
  NFR10.22.
- The free instance's sleep behaviour from `aidlc/spaces/default/memory/team.md` >
  Deployment > Runtime limits.
