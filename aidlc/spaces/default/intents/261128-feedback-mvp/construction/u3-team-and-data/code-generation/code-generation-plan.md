# Code Generation Plan — u3-team-and-data

## Summary

- **Builds:** migration 006 (the indexes the cascade and the export need, checked
  against what 001 already created); `core/csv_safety.py`, one neutraliser shared with
  U5; `GET /api/records/export` streaming eight columns by `id` keyset; the owner-only,
  slug-confirmed `DELETE /api/workspaces/{id}`; the four membership routes; a module
  of role and owner-target checks.
- **Touches:** `backend/app/routes/records.py` (new), `routes/workspaces.py` (the
  delete gains the confirmation and the owner check), `routes/members.py` (new),
  `services/records_export.py` (new), `core/csv_safety.py` (new),
  `migrations/006_export_and_cascade_indexes.sql`, `backend/tests/`.
- **Tests:** ~30 — the nine gate tests and three `requires_test_db` ones.

## The correction this plan carries

The design's "they do not duplicate 001" paragraph was wrong (its review R-01). The
plan starts by listing what `001_u1.sql` really created, because a duplicate index is
not fatal but a *missing* one is slow in a way nobody notices until a delete times out:

| Already in 001 | Still needed |
|---|---|
| `idx_feedback_records_workspace_submitted_at (workspace_id, submitted_at)` | `(workspace_id, id)` for the export's order |
| `idx_analysis_results_run (run_id)`, `idx_analysis_results_feedback (feedback_id)` | `(workspace_id)` for the cascade's first leg |
| `idx_theme_mentions_run (run_id)`, unique `(theme_id, feedback_id, run_id)` | `(workspace_id)`, and `(feedback_id)` — the second is the per-row leg |
| `idx_trend_points_run (run_id)` | `(workspace_id)`, `(theme_id)` |
| `idx_recommendations_run (run_id)` | `(workspace_id)`, `(theme_id)` |
| — | `idx_import_run_files_workspace (workspace_id)` |

## Steps

- [x] **1. Migration 006, verified against 001.** `006_export_and_cascade_indexes.sql`
  is written, **applied** to the live project, and verified by querying `pg_indexes`:
  all **nine** indexes exist and no two are identical.
- [x] **2. `core/csv_safety.py`.** `neutralise_for_export(value)` — prefixes `'` when a
  value starts with `= + - @`, tab or CR, leaves a value that already starts with `'`
  alone, and renders `None` as an empty cell (the export's nullable columns). The names
  moved here from `services/public_form.py`, which now imports and re-exports them, so
  there is one definition and U2 is untouched (NFR-S6, TS5).
- [x] **3. `services/records_export.py`.** The ceiling (`count_records`,
  `refuse_if_too_large`) runs before the first byte; the stream then reads the run once,
  writes the BOM and header, and pages 200 records by `id ASC`, one analysis read per
  page, eight columns, ending on an empty page. `EXPORT_PAGE_ROWS` and
  `EXPORT_MAX_RECORDS` are settings with working defaults (TS2, TS9).
- [x] **4. `routes/records.py`.** `GET /api/records/export`: role gate, then the count,
  then `StreamingResponse` with `text/csv; charset=utf-8`, `Cache-Control: no-store`,
  `X-Content-Type-Options: nosniff`, and the filename from `session.workspace_slug`.
  One `[export]` log line per outcome: streamed, refused, denied, failed.
- [x] **5. The delete.** In `routes/workspaces.py`, in this order: `assert_role(owner)`,
  compare the path id with `session.workspace_id` (404, before any load), load the row
  (404 if gone), compare `?confirm` with its slug (`400`, field `confirmation`), then
  one delete. `204` is answered after the statement returns, never from what it returned
  (TS7, NFR-RL4). One `[delete]` line per outcome.
- [x] **6. `routes/members.py`.** List, change role, remove, leave. `assert_role` for the
  caller, then the owner-target check: an owner is not demoted, not removed, and cannot
  leave. A foreign membership is 404, never 403. `/members/me` is delegated from the
  `{member_id}` route because FastAPI matches in declaration order.
- [x] **7. Tests** — 37 in `test_records_export.py`, 16 in `test_members.py`, 4 delete
  tests in `test_contract.py`. The three `requires_test_db` claims are still skipped.
- [x] **8. Record.** `code-summary.md`, `source-manifest.json` and `traceability.json`
  are written; the unproven claims are named there rather than implied.

## Risks this plan carries, in the open

| Risk | Handling |
|---|---|
| `requires_test_db` tests skip, so paging, memory and delete-at-volume are unproven | said in the summary and in traceability; a local Supabase stack closes it |
| The export route is claimed by U4 in C7 note 6 | the design records the supersession; the contract must be amended before U4 is built, or two handlers will shadow each other |
| A destructive test would be run against the real project if someone sets `SUPABASE_TEST_URL` carelessly | the test creates and deletes a workspace whose id starts `ws-sql-test`, never an existing one |
| `csv_safety` is shared with U5 before U5 exists | it is written and tested here; U5 imports it rather than copying |

## Execution record

**What runs, and what was proven against the live project**

| Claim | How it was proven |
|---|---|
| The export streams real records | 28 records from `ws-ee13a9034ddd` through the live PostgREST: 8 columns, 28 of 28 rows carrying `category` and `sentiment` from the last completed run, and no cell beginning with a formula leader |
| The ceiling refuses | the same workspace with `EXPORT_MAX_RECORDS` set below its count: `413 export_too_large`, `field: "records"` |
| The count is cheap | one `count=exact` read with `limit 1`; a recording double asserts that the refusal issues **one** count and **zero** record reads |
| The indexes exist | `pg_indexes` on the live project: nine of nine |
| The suite | 258 passed, 8 skipped; backend coverage 95.32% |

**Corrections this build made to its own design** (all recorded in
`functional-design/` and in `traceability.json`):

- `AC1.3.1–1.3.9` and `AC1.4.4` were cited for the role matrix and tenancy. Neither is
  those criteria's subject: `AC1.3.x` is US1.3's folder run and `AC1.4.4` is the no-date
  dedupe rule. The real ones are `AC1.2.3` and `AC4.2.3`.
- `BR10.9` said the mismatch field is `confirm`; the spec's error table and NFR-S10 say
  `confirmation`. The query parameter is still `confirm`; the error field is
  `confirmation`.
- `BR10.11` expected `404` on a second delete. The membership cascades with the
  workspace, so the second request has no session at all and is refused `403`
  `create_workspace`. The rule now says that.
- `FR1.3` is `Deferred (partial)`: the role matrix is built and tested, the invite is
  not offered in v1 (the person's decision).

## Testing Contract

```json
{
  "version": 1,
  "methodology": "custom",
  "source": "team",
  "ordering": "Write the scenarios for a Bolt before implementing it, then implement each of its layers, then write and run that layer's unit and contract tests before the Bolt is done.",
  "scope": "mvp",
  "test_strategy": "standard",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "Tests are a first-class deliverable in every Bolt. This repository starts from zero —\nno test file, no runner, no CI step — so the posture below is what we hold ourselves\nto from the first Unit onward.\n\n- **Methodology**: custom\n- **Methodology evidence**: we use a deliberate mix, so neither `test-first` nor\n  `test-after` describes us. Scenarios are written **before** the work: the\n  walkthrough steps, the business rules BR1.1–BR8.1, and the boundary cases for the\n  priority bands and the trajectory thresholds are written down as the acceptance\n  scenarios a capability has to satisfy, before any implementation of it exists. Unit\n  tests are written **after** the work: once a layer is implemented, its tests are\n  written against the real code and run before the Bolt is done. The scenarios fix\n  what \"correct\" means up front; the unit tests pin the implementation to it\n  afterwards. This is also why the field is `custom` rather than one of the four stock\n  values.\n- **Ordering**: Write the scenarios for a Bolt before implementing it, then implement\n  each of its layers, then write and run that layer's unit and contract tests before\n  the Bolt is done.\n- **Coverage floor**: 80% line coverage over the **whole repository** — backend and\n  frontend alike, existing code as well as new — not delta coverage against the\n  Construction baseline. The person affirmed whole-repository coverage explicitly,\n  knowing the baseline is 0% across roughly 5,800 lines, so the floor is a target this\n  intent works toward and has to be met rather than a measurement that passes on an\n  untouched tree. Build and Test verifies the floor and may not lower it to make a\n  step pass.\n- **Test types**: unit tests for every business rule (BR1.1–BR8.1) plus boundary\n  tables for the priority bands and the trajectory thresholds; FastAPI `TestClient`\n  contract tests over every route with a happy path, a validation failure and a\n  dependency-absent path; frontend tests for the two contexts' session-resolution,\n  demo-fallback and tenant-switch behaviour; one headless walkthrough of the\n  demonstration sequence.\n- **Tooling**: `pytest` with `pytest-cov` and `TestClient` on the backend; `vitest`\n  with `@testing-library/react` and `playwright` on the frontend. None of it is\n  installed yet — the first Bolt that adds tests brings its runner with it, in the\n  same change.\n- **Rules**: every test file covers the happy path plus at least two error or edge\n  cases; no test that passes regardless of the implementation; the suite runs before\n  merge and a red suite blocks the merge.\n- **The gap we carry**: there is no existing suite to keep green, so \"the existing\n  tests still pass\" cannot be honoured for legacy code until that code is covered.\n  When a regression is found, it is fixed together with the test that would have\n  caught it."
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "custom",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Verify the existing test runner/configuration and record the exact unit-scoped command.",
      "Custom ordering - Write the scenarios for a Bolt before implementing it, then implement each of its layers, then write and run that layer's unit and contract tests before the Bolt is done.",
      "Implementation and tests - preserve that exact ordering; do not convert it to layer-local TDD.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:2d9f443c19de2eb63af177f1cb3623e827dedd7869604a6fdee2e1b3098444f5",
  "contract_sha256": "sha256:72573266ed4e995a03764508f70fa648268fd6d16b53977c3a91fbf47117c0c2"
}
```
