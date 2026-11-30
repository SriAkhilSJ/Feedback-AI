# Code Summary — u3-team-and-data

**Built:** the records export, the workspace deletion, the membership routes, one shared
CSV neutraliser, and migration 006. **Suite:** 264 passed, 8 skipped, backend coverage
96%. **Applied to the live project:** migration 006, and a real export of
`ws-ee13a9034ddd` through the live PostgREST.

**After review-01:** the review's two Major and four Minor findings are closed. The
recording double now records the page bound it was asked for (the reviewer verified the
test fails when the bound is removed), a database failure on the delete answers `503
database_unavailable`, BR10.11's correction reached every twin, the owner-target refusal
carries the `forbidden` code, the delete has its own 401 test, the filename strips anything
outside `[a-z0-9-]`, and the two pieces of dead surface are gone.

**After review-02:** two Minor findings remained and are closed too. BR10.11's last two
sentences (`reliability-requirements.md`'s exactly-once paragraph and the functional
spec's open question 2) now say what happens, and NFR-S12's exemption count is asserted in
`test_both_routes_together_issue_exactly_two_unscoped_statements`, which runs one export
and one delete on the same recording double and compares the exact multiset of unscoped
statements — six, being the identity bootstrap's two reads per request plus the delete's
two — against what the design names. A seventh unscoped statement of any shape fails it.

**Review-03 (the engine's record):** `READY`, zero Critical, zero Major, one Minor about a
docstring, fixed here.

## What a person can do now that they could not before

| Capability | Route | Who |
|---|---|---|
| Download every record with its category and sentiment | `GET /api/records/export` | owner, admin |
| Delete the workspace and everything in it | `DELETE /api/workspaces/{id}?confirm=<slug>` | owner |
| Read the member list | `GET /api/workspaces/{id}/members` | any role |
| Change a role, remove someone, leave | `PATCH`/`DELETE /api/workspaces/{id}/members/...` | owner, admin — and leave, for anyone but the owner |

The membership routes are built and tested but cannot be reached in v1: invites are out
by the person's decision, so a workspace has one member, its owner. That is recorded as
`FR1.3 Deferred` in `traceability.json` (its target line says "partial": the role matrix is
built, the invite is not) rather than claimed as delivered.

## The export, in one paragraph

A role check, then one `count=exact` read with `limit 1`, then a refusal at
`EXPORT_MAX_RECORDS` (50,000) or a stream. The stream reads the last completed run **once**,
writes a UTF-8 BOM and the eight-column header, then pages 200 records by `id ASC`, does one
`in_` analysis read per page pinned to that run, neutralises every cell, and yields the page.
The loop ends on an empty page, never a short one. Memory is one page, whatever the
workspace holds; the ceiling exists for wall-clock and proxy patience, not for memory, and
saying which one protects what is the difference between a bound and a hope.

## Decisions this build made, with the reason

| Decision | Why |
|---|---|
| The count is a `413` refusal, not a truncation | A file the browser has already started receiving is a file it will trust. A truncated CSV opens without complaint |
| A count the driver cannot report is a `503` | A guard whose measurement is unavailable is a guard that has been removed |
| The filename comes from `session.workspace_slug`, not a fresh row read | One source for a header value, and that slug was restricted to `[a-z0-9-]` when the workspace was created. A second read is a second chance to put a quote or a CR into a header |
| `id ASC`, not `submitted_at` | `submitted_at` is nullable and not unique: a NULL cursor ends the loop and truncates the file, a tie at a page boundary skips a row |
| `neutralise_for_export` moved to `core/csv_safety.py`, re-exported by `public_form` | Two copies of a safety rule drift. U2's call sites and tests did not change |
| The refusal field is `confirmation`, the query parameter is `confirm` | The parameter is transport; the field names what the person got wrong. BR10.9 and the spec's acceptance row disagreed and are corrected |
| `204` after the delete, never from what the delete returned | NFR-RL4: the `404` comes from the pre-read the confirmation needs. A second source of truth about whether the workspace existed is a second answer to disagree with the first |
| The membership routes log nothing | The observability design says exactly two events are worth a line — an export and a deletion — and a third line is instrumentation nobody asked for. Adding one would also put `session.role` in a route module for a reason other than the two lines NFR-O1/O2 require |

## What the tests prove, and what they do not

Proven in the gate: the eight columns and their order; the empty analysis columns when no
run has completed; the analysis of the last completed run filling the last two; no cell of
a produced file beginning with a formula leader; the apostrophe being the only change; every
record exactly once across pages; peak memory under 32 MB for 5,000 records; the email
column never exported; the session slug in the filename with `nosniff` and `no-store`; one
count and zero record reads on a refusal; `413` and `503`; a member refused before a byte;
an absent and a foreign membership answering identically with the same call count; the role
check preceding any target lookup; no personal data in a log line; the export issuing no
write at all; every statement carrying the workspace filter; and the owner rules on
change, removal and leaving.

Not proven, and named rather than implied:

- **NFR11.2** — the per-page CPU benchmark (and its 10× regression guard) is not written.
- **NFR11.3 / NFR11.5** — the whole-file p95 and the delete-at-volume 5 s are not measured:
  there is no test database and no seeded workspace. The *mechanism* for the delete is
  confirmed (nine indexes, `pg_indexes`), the time is not.
- **NFR11.11** — the manual open of a produced file in Excel and LibreOffice. Only a person
  opening it proves the reader treats the marked cells as text.
- **NFR11.21** — no `EXPLAIN` plan is captured; the indexes themselves are confirmed.
- **The whole-repository coverage floor** — still unmet, and still not this Unit's to meet:
  the frontend has no test runner (U1's `A-11`), so backend coverage of 96% is a
  backend number.
