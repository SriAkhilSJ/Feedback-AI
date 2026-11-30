# CI/CD Pipeline — u2-public-form

**Upstream:** `infrastructure-design/infrastructure-specification.md`, `nfr-requirements/performance-requirements.md` (NFR-P6), `inception/contract-design/contract-summary.md`, `aidlc/spaces/default/memory/team.md` (Deployment)

## What exists today

The suite exists and passes: **171 tests, 96% backend coverage** (`check.ps1` runs
it). What does not exist is the **pipeline** that would run it automatically, and
the **frontend runner** the whole-repository floor needs. The team's own record
still says the suite has not been built; that sentence is now out of date and the
measured state above supersedes it (review-01 R-13).

## What the gate must run, and what each check catches

| Check | Catches | Blocking |
|---|---|---|
| `python -m pytest backend/tests` | Everything the suite covers; **171 tests today** | yes |
| `--cov-fail-under=80` | The team's affirmed floor (backend half; 96% today) | yes |
| `npm --prefix frontend run lint` | The only configured style tool | yes |
| **`npm --prefix frontend run build`** | A frontend that cannot build — the team's gate names a production build and nothing runs one today (review-01 R-05) | yes, and it belongs in `check.ps1` until the pipeline exists |
| `python -m compileall backend/app` | A syntax error in a module no test imports | yes |
| The deploy check in `monitoring-design.md` | A route that deploys green and refuses every visitor | yes, post-deploy |
| Migration 005 applied | The code needing a table that is not there | **manual**, and named as such |

## The concurrency test: where it can actually run (review-01 R-06)

The earlier claim — "no test database exists, so it is skipped" — was too
convenient. The SQL under test is ordinary Postgres and runs free locally:

| Route | How | Status |
|---|---|---|
| **Supabase CLI local stack** (`supabase start`) or a CI Postgres service container, with 001–005 applied | the same functions, the same constraints, disposable | **the intended home of NFR-P6** |
| A scratch hosted project via `SUPABASE_TEST_URL` | works, costs a project | fallback |
| Production | never | — |

Until one of the first two exists, the test is marked `requires_test_db` and the
claim is reported **unproven**, not green. The unexecuted 005 already contained a
not-null defect an execution would have caught on the first submission — which is
the argument for running it rather than reasoning about it.

## Deployment order for this Unit

1. Apply migration **005** to the target project (by hand, SQL editor).
2. Add `PUBLIC_RATE_LIMIT_SALT` (`sync: false`) and `TRUST_PROXY_HEADERS=1` to
   `render.yaml` and to `backend/.env.example`, then set the salt's value in the
   Render dashboard (review-01 R-12: a Blueprint re-create otherwise launches
   without a salt and the route answers `503`).
3. **Confirm the service-role key is populated** in Render. `render.yaml` declares
   it `sync: false`, so nothing in the repository proves it is set, and
   `database.py` silently falls back to the publishable key when it is empty — the
   fallback this design says never happens (review-01 R-09). Making that fallback
   refuse for this route is `D7`.
4. Deploy the API; the `/health` gate in `monitoring-design.md` must pass.
5. Deploy the frontend if U5's page is part of the same release.
6. Run the deploy check in `monitoring-design.md`, including **step 4's open-door
   `201`** — the refusal path alone is satisfied by a broken route.

A step missing at 1–3 does not necessarily fail loudly: a missing table leaves
`/health` `healthy` (it probes `workspaces`, not the new table), which is why the
deploy check asserts the table directly and why step 4 exists.

## Rollback

Reverting the commit removes the route. It does **not** reverse the schema, and the
earlier "empty and harmless" line was wrong (review-01 R-11):

| What a revert leaves | Why | What to do |
|---|---|---|
| `public_submission_events` with up to an hour of `request` and `admitted` rows | Nothing sweeps once the route is gone | Accept (the rows are inert), or delete them by hand |
| Both functions, still granted to `service_role` | A revert does not run DDL | A forward migration `006` that drops both functions, run if the Unit is withdrawn |
| A live public page in front of a removed route, if U5 shipped with it | Same release | Revert U5's page with it |

## Pipeline changes this Unit would like, in priority order

| Priority | Change | Why |
|---|---|---|
| 1 | Create the pipeline at all (U1's `ci-pipeline` stage) | Today nothing blocks a broken merge |
| 2 | A frontend test runner (`vitest`) | The 80% whole-repository floor cannot be met without it (review-02's A-11, still open) |
| 3 | A scratch Supabase project for `requires_test_db` tests | Turns NFR-P6 from unproven into proven |

## Sources

- The absent pipeline and the affirmed floor from `aidlc/spaces/default/memory/team.md` > Testing Posture and Deployment.
- The check list from `check.ps1`, the intent's recorded verification command.
