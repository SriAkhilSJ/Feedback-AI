# Code Generation Plan — u2-public-form

## Summary

- **Builds:** migration 005 (one table, three indexes, RLS, two `SECURITY INVOKER`
  functions with their grants); the public submission route and its seven
  components; a pure-ASGI body-ceiling middleware; the `/health` `public_form`
  block with a 503-on-degraded answer; four settings with their refusal rules.
- **Touches:** `backend/app/main.py`, `config.py`, `database.py`, `core/errors.py`,
  a new `routes/public.py` and `services/public_form/`, `migrations/005`,
  `backend/.env.example`, `render.yaml`, `check.ps1`, `backend/tests/`.
- **Tests:** ~34 new — resolver, validator, ceiling middleware, door, gate,
  admission mapping, the route's five refusal shapes and one success, config
  refusals, plus a real-SQL suite for the two functions.

## Why this order

Step 1 exists to settle review-02's two outstanding Criticals. The migration was a
sketch in the design; here it becomes DDL that runs, and the concurrency truth of
the whole Unit is proven or disproven before any Python is written against it.

## Steps

- [ ] **1. Write and apply migration 005, for real.** `backend/database/migrations/005_public_form.sql`:
  `public_submission_events` (`id`, `workspace_id` FK **ON DELETE SET NULL**,
  `caller_hash`, `outcome` CHECK `('request','admitted')` NOT NULL, `message_key`,
  `accepted_at`); three indexes — `(workspace_id, caller_hash, accepted_at DESC)`,
  `(caller_hash, accepted_at DESC)`, `(accepted_at)`; `ENABLE ROW LEVEL SECURITY`
  with **no policy**; `public_request_gate(...)` and `public_submission_attempt(...)`
  as `SECURITY INVOKER` with exact `REVOKE … FROM PUBLIC, anon, authenticated` and
  `GRANT … TO service_role`. The admitted insert carries `outcome='admitted'`.
  Apply, then read back `proacl` and `relrowsecurity` in the same session.
- [ ] **2. Settings and their refusals** — `PUBLIC_RATE_LIMIT_SALT` (≥32 bytes),
  `TRUST_PROXY_HEADERS` (exactly `1`/`0`), `PUBLIC_RATE_LIMIT_PER_HOUR` (5),
  `PUBLIC_PROBE_LIMIT_PER_HOUR` (60), `PUBLIC_MAX_BODY_KB` (32, module constant).
  A helper `public_form_config_ok()` returns the missing names; the route answers
  `503` and `/health` reports them.
- [ ] **3. `CallerKeyResolver`** — `ipaddress`; IPv4-mapped IPv6 → its IPv4 form;
  IPv6 → `IPv6Network(f"{ip}/64").network_address`; IPv4 → itself; last
  `X-Forwarded-For` hop only when trusted and only if it parses; else the peer.
  `sha256(salt + network)`.
- [ ] **4. `BodyCeilingMiddleware`** — pure ASGI, registered in `create_app`
  outside the routers, active for `/api/public/`; `Content-Length` check first,
  then a counting `receive` wrapper; answers `413` in the shared envelope without
  buffering.
- [ ] **5. `DoorResolver`** — slug → `(workspace_id, open)`; open only when the
  flag is explicitly true and the slug suffix is 16 hex characters; unknown, closed
  and weak are one 404 shape.
- [ ] **6. `RequestGate`** — calls `public_request_gate`; maps `over_budget` to
  `429` with the wait; owns the 10-second sweep bound.
- [ ] **7. `SubmissionValidator`** — trimmed message 1..`MAX_FEEDBACK_TEXT_CHARS`;
  email parses and ≤320; name ≤320; rating dropped outside 1–5;
  `contains_identifier(mask(message))` must be false; name/email neutralised for
  export (leading `= + - @`, tab, CR → `'`-prefixed).
- [ ] **8. `AdmissionService`** — one `rpc` call; maps `stored` → 201,
  `repeat` → 201 with `repeat_suppressed` logged, `rate_limited` → 429.
- [ ] **9. `routes/public.py`** — the route, the acknowledgement, `Retry-After` on
  both 429s, the six log outcomes, no id/count/theme in any body.
- [ ] **10. The two U1 changes this Unit needs (`D6`, `D7`)** — `AppError` gains
  `headers` passed through by the handler; `CORSMiddleware` gains
  `expose_headers=["Retry-After"]`; `/health` answers **503** when degraded and
  gains the `public_form` block; `database.py`'s publishable-key fallback is
  refused for this route.
- [ ] **11. Tests** — per `unit-test-instructions.md`; the contract suite runs the
  route against a stubbed admission, the `requires_test_db` suite runs the SQL.
- [ ] **12. Documentation and gate** — `.env.example` and `render.yaml` gain the two
  variables; `check.ps1` gains `npm --prefix frontend run build`; the code summary
  records what changed and what is still unproven.

## Risks this plan carries, in the open

| Risk | Handling |
|---|---|
| The SQL cannot be tested without a database | `requires_test_db` suite, run against the Supabase CLI local stack or a CI Postgres; until it runs, NFR10.6 is reported **unproven**, never green |
| Two U1 files change under a different Unit's ownership | `D6`/`D7` in `traceability.json`; the changes are additive and covered by new tests |
| `AppError.headers` touches every error path | One test per error family asserting the header map is absent unless set |
| The route must not leak which 404 it was | A single test that asserts byte-identical bodies for unknown, closed and weak slug |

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
