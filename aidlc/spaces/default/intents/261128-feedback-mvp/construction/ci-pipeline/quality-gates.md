# Quality Gates

Every gate below blocks a merge. A gate that only warns is a gate that is already off.

| Gate | Threshold | Where | What it protects | If it fires |
|---|---|---|---|---|
| Backend tests | 312 passing, 0 failing | `ci.yml` backend job, `check.ps1` | every route, rule and contract the product claims | fix or revert; a red suite blocks the merge |
| Backend coverage | **80%** over `backend/app` | `--cov-fail-under=80` | the four units' behaviour | add the test, not an exclusion |
| Frontend tests | 49 passing | `ci.yml` frontend job | the five states, the primitives, the API client | fix or revert |
| Frontend coverage | **80% lines**, 75% functions, over the modules this intent wrote | `vitest --coverage` thresholds | the new client code | a threshold is raised as tests land, never lowered |
| Frontend lint | 0 errors (2 rules) | `npm run lint` | hooks order, export shape | fix the code |
| Production build | succeeds | `npm run build` | the SPA compiles at all | fix the import |
| Bundle budget | entry **≤ 200 KiB gzip** | `check:bundle` | the first thing a signed-in person downloads | lazy-load; do not raise the number |
| Python compile | every module imports | `compileall` | a syntax error reaching production | fix it |
| Health | `200` with `database_connected: true` | post-deploy, `check.ps1` | the deploy actually works | redeploy or revert |
| Walkthrough | the eight steps pass on real data | by hand, post-deploy | the product works for a person | not a merge gate; a deployment is not done until it passes |

## The floor, stated precisely

The team asked for **80% line coverage over the whole repository**. What is enforced today:

| Scope | Coverage | Gate |
|---|---|---|
| `backend/app` | **94.72%** | 80%, blocking |
| the frontend modules this intent wrote (lib, hooks, primitives, API client) | **98.04%** | 80% lines, blocking |
| the pre-existing frontend screens | **not measured** | none — and that is the gap |

So the repository-wide number is not yet 80%: the legacy screens (Dashboard, FeedbackAnalysis,
Settings, UploadDatasets, Landing and the contexts) have no tests. Adding them is the single
highest-value follow-up, and `build-and-test/test-results.md` records it as such rather than letting
a green pipeline imply otherwise.

## What is deliberately not a gate

| Candidate | Why not |
|---|---|
| A visual diff | needs a baseline service and a browser binary this project does not run |
| A dependency scanner | a real decision with a maintenance cost; the security controls are asserted in the suite instead |
| A performance budget in CI | no deployed harness; the measured targets are in `performance-test-instructions.md` |
| A staging deploy | the team chose straight-to-production with a commit revert as the rollback |

## Who can bypass a gate

Nobody, in code: the workflow has no `continue-on-error` and the local script exits non-zero on any
failure. A person can still merge a red PR with a repository-owner override — that is GitHub's
permission model, not this pipeline's, and doing it should be treated as an incident.
