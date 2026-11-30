# Code Generation Plan — u4-reports

## Summary

- **Builds:** the six-section PDF, the report CSV, and the three additive C7 fields they
  need from U1's dashboard read.
- **Touches:** `backend/app/services/reports/` (new package: `facts`, `compose`,
  `render_pdf`, `render_csv`), `backend/app/routes/reports.py` (new),
  `backend/app/main.py` (router), `backend/app/services/dashboard.py` (D1 fields),
  `backend/app/routes/dashboard.py` (pass them through), `backend/tests/`.
- **Tests:** ~34. Four layers: compose (pure), renderers (bytes and rows), route (status and
  headers), and the three fields added to U1.

## What this plan must do before it builds a document

The NFR design found that three fields the report needs do not exist: `startedAt`,
`finishedAt` and `previousRunId`. Without them, sections 1 and 6 can only print their
"nothing to compare" fallback, and BR11.12's three branches collapse into one.

**Step 1 is therefore a U1 change**, and it is additive under C7 rule 3: `build_dashboard`
gains the run's own window from the run row it already selects, and the predecessor from the
same rule `runs.py` already implements (`_previous_completed_run`). Nothing is removed, no
response key changes meaning, and U1's own tests keep passing.

## Steps

1. **U1: the three C7 fields.** `services/dashboard.py` reads `started_at` / `finished_at`
   from the run row it already has, and the predecessor's id through the existing
   `_previous_completed_run`; `routes/dashboard.py` passes `startedAt`, `finishedAt`,
   `previousRunId` through. Tests: the window appears when the run row has dates; the
   predecessor is the previous completed run or `None`; a first run yields an explicit
   `null`, not a missing key.
2. **`services/reports/facts.py`.** `ReportRunFacts`, `ReportFact`, `ReportSection`. A fact
   carries section, item, value, unit, label, note — and `value` may be `None`, which is how
   "could not be read" and "not measured" reach a renderer as a state rather than a string.
3. **`services/reports/compose.py`.** Six section builders; the three `n/a` shapes; the three
   trend branches; one formatting function (CSAT 1 dp, NPS 1 dp, sentiment 3 dp, intensity 2
   dp, delta 1 dp with sign); the derivation constants quoting `metrics.py`.
4. **`services/reports/render_pdf.py`.** reportlab: A4, the styles table, one `Table` per
   section, `Paragraph` for every long cell **with `html.escape`**, plain strings for numbers,
   the glyph counter. Reads facts; owns nothing else.
5. **`services/reports/render_csv.py`.** `csv.writer` over the same facts, `utf-8-sig`, CRLF,
   `neutralise_for_export` **only for `str` values**. Yields rows.
6. **`routes/reports.py`.** `GET /api/reports/{format}`, `Literal["pdf","csv"]`; session,
   role tuple, `build_dashboard` (409 on no run), the three bounded metadata reads, the
   `degraded` path, the headers, and the outcome line.
7. **`main.py`.** Register the router under `/api`.
8. **Tests** — per `unit-test-instructions.md`: compose, both renderers, the route's
   refusals and headers, the D1 fields, and the recording-double assertions on the reads.
9. **Record.** `code-summary.md`, `source-manifest.json`, `traceability.json`; name what is
   unproven (p95, PDF text extraction, the theme ceiling).

## Risks this plan carries, in the open

| Risk | Handling |
|---|---|
| The document's bytes change with the generation time | tests assert facts and markers, never a byte-for-byte file |
| `reportlab` on a 512 MB instance | memory test at 500 themes; the import is at module scope, paid once |
| A workspace with thousands of themes makes a huge PDF | no top-N cut (FR4.6); the mitigation is named in the NFR design and not built |
| The D1 change touches U1, which is already approved | additive under C7 rule 3; U1's tests must stay green, and this plan's step 1 is the only cross-Unit write |

## Execution record

_(filled during the build)_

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
