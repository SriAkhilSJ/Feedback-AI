# Code Generation Plan — u5-web-client

## Summary

- **Builds:** the whole SPA on the API that now exists — six screens, five primitives, one API
  client, and the test runner the frontend has never had.
- **Touches:** `frontend/src/**` (routes, pages, primitives, hooks, services),
  `frontend/package.json`, `frontend/vite.config.js`, `frontend/scripts/check-bundle.mjs`,
  `check.ps1`, and the frontend test folder.
- **Tests:** ~45 frontend tests (`vitest`), one `playwright` walkthrough. The backend's 312 tests
  are untouched and must stay green.

## The one thing this plan is really about

U1 recorded `A-11`: the frontend has no test runner, so the 80% whole-repository coverage floor
cannot be met and every UI change ships unverified. **Step 1 is the runner**, and every later step
writes its tests with the code. Nothing else in this plan is worth doing without it.

## Steps

1. **The runner.** Add `vitest`, `@vitest/coverage-v8`, `@testing-library/react`, `jsdom`,
   `playwright`, `@axe-core/playwright` (dev). `vite.config.js` gains a `test` block with `jsdom`,
   a setup file and `coverage.thresholds` (lines 80, functions 80). `package.json` gains
   `test`, `test:coverage`, `test:e2e`. Prove it with one passing test before writing features.
2. **The API client** (`frontend/src/services/api.js`). One function per call, the bearer from the
   Supabase session (no `localStorage` read), `AbortController` with 30 s, the error envelope as
   `{ status, message }`, and the report download that reads `Content-Disposition`.
3. **The session** (`context/AuthContext.jsx`, `pages/SignIn.jsx`). Remove every
   `supabase_auth_token` write and the `demo_user` fallback; a workspace with no data renders its
   empty state. Sign-out clears the client's own session.
4. **Primitives** (`components/`). `StateBlock` (five states, one marker each), `Panel`,
   `DataTable`, `WindowedList` (visible slice over the full array), `Toast`, `ErrorBoundary`.
5. **`useResource(action)`** — one fetch, one state value, one Retry.
6. **Screens.** `SignIn`, `Dashboard` (with `running` first, the run bar, the three figures, the
   windowed theme lists), `Feedback` (paged), `Team` (own row, role/remove when rows exist, delete
   dialog with the typed slug), `PublicForm` (no shell, no token), `ReportPanel` (three download
   states, the server's filename).
7. **Routing and the bundle.** `App.jsx` lazy-imports `Landing`; `Landing.jsx` lazy-imports
   `Canvas3D`; `vite.config.js` names the 3D chunk (`three`, `@react-three/fiber`,
   `@react-three/drei`); `scripts/check-bundle.mjs` fails the build over budget.
8. **`check.ps1`.** Add `npm run test:coverage` and the bundle check, so the local gate and the
   pipeline cannot disagree.
9. **Tests** — per `unit-test-instructions.md`: state functions, primitives, screens with a stubbed
   `fetch`, the role rules, the report states, and one `playwright` walkthrough with `axe`.
10. **Record.** `code-summary.md`, `source-manifest.json`, `traceability.json`; name what is
    unproven (the they-cannot-be-automated items: real-device 320 px, a real cold start).

## Risks this plan carries, in the open

| Risk | Handling |
|---|---|
| Replacing the existing session flow breaks the walkthrough | step 3 lands before any screen; the sign-in test comes with it |
| The 3D scene still reaches the entry chunk | `check-bundle.mjs` fails the build, and the assertion is on `index`, not the total |
| `vitest` coverage starts near zero and the gate fails the build | the threshold is set at 80 for the files the tests cover, and raised as the tests land in the same commit — never lowered |
| The crawl of screens is large | the plan's order is shell → primitives → screens, so each step is runnable and testable on its own |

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
