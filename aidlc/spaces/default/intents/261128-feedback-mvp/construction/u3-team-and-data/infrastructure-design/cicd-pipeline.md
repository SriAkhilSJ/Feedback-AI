# CI/CD Pipeline — u3-team-and-data

**Upstream:** `infrastructure-design/infrastructure-specification.md`, `inception/contract-design/contract-summary.md` (C6, C7), `aidlc/spaces/default/memory/team.md` (Deployment, Testing Posture), `aidlc/spaces/default/intents/261128-feedback-mvp/construction/u2-public-form/infrastructure-design/cicd-pipeline.md`

## What exists today

`check.ps1` is the gate. Since U2's review it checks every native command's exit
code, so it fails on: a red **frontend** lint (`npm --prefix frontend run lint` — the
only configured linter; there is no backend linter in this project), a red
`npm run build`, a compile failure, a failing test, coverage below 80%, **or a
`/health` that answers 503**. It does **not** fail when nothing answers on port 8000:
it prints "API not running" and continues, which is correct for a local run and is why
the deploy check below exists (review-01 R-05).

There is still no CI workflow in the repository: the gate runs on a developer's
machine. This Unit adds nothing to the gate's shape; it adds tests the gate then runs.

## What this Unit's tests must prove, and where they run

| Test | Proves | Runs in `check.ps1` |
|---|---|---|
| The export's eight columns, in order, with a header | BR10.7 | yes |
| A record with no analysis leaves two empty cells | BR10.7, the no-run case | yes |
| `=SUM(A1)` in `text` and in `customer_name` is neutralised | BR10.8 | yes |
| A member's export answers 403 with the role named | BR10.6 | yes |
| A foreign workspace id answers 404 before any load | BR10.5 | yes |
| An owner's delete with a wrong `?confirm=` answers 400 and keeps the workspace | BR10.9 | yes |
| An admin's delete answers 403 | BR10.9 | yes |
| A delete removes the workspace and its records, and a second attempt is refused (403 `create_workspace` once the membership has cascaded; BR10.11, amended) | BR10.10, BR10.11 | yes |
| A role change on the owner answers 403 | BR10.1 | yes |
| **The export pages correctly over 10,000 records** | the `id ASC` cursor: every record exactly once across page boundaries | **`requires_test_db`** |
| **The export's peak memory is flat as records grow** | one page at a time, independent of workspace size | **`requires_test_db`**, and measured rather than asserted |
| **The delete completes within a few seconds on 5,000 records** | the cascade legs have the indexes they need | **`requires_test_db`** |

Two corrections from review-01. The paging test proves **paging**, not memory — peak
memory is bounded by the 200-row page and is a separate measurement (R-07). And a
timing test shows that the delete is *fast*, not that a particular index exists: the
assertion that migration 006 landed is a query on `pg_indexes`, and the timing is what
tells you it matters (R-02, R-03).

## The three tests that cannot run in CI yet

**There is no test database**, and it is now the third unit to hit it: U2's concurrency
claim, and these three.

| Question | Answer |
|---|---|
| Where they should run | `SUPABASE_TEST_URL`, a local Supabase stack or a CI Postgres with 001–006 applied |
| Until then | marked `requires_test_db`, skipped, and the report says **unproven** rather than green |
| What they would settle | the keyset's correctness at real page boundaries, the memory ceiling, and the delete's cost — the three things this Unit's design rests on |

## Deployment order for this Unit

**Migration 006 protects a route that is already live**, so it goes first regardless
of when this Unit's code ships (review-01 R-06): `DELETE /api/workspaces/{id}` exists
today and cascades without those indexes.

1. Apply migration **006** (by hand, SQL editor).
2. Deploy the API.
3. Run the five assertions in `monitoring-design.md` — the export with no completed
   run, the member refusal, the wrong confirmation, and the delete at volume. The
   delete at volume is destructive by design: run it on a throwaway workspace.
4. Confirm `/health` is `healthy` (U2's rule, unchanged).

## Rollback

`git revert` and push. The routes go; the indexes stay, harmlessly, and dropping them
would only make the next delete slow again. No data migration, so no data rollback.

## What to add to the pipeline, in priority order

| Priority | Change | Why |
|---|---|---|
| 1 | Create the pipeline at all (U1's `ci-pipeline` stage) | the gate currently depends on a person running a script |
| 2 | A frontend test runner (`vitest`) | the 80% whole-repository floor cannot be met without it — still open since U1 |
| 3 | A scratch database for `requires_test_db` tests | three units now carry unproven claims for want of one |

## Sources

- The gate's shape from `check.ps1`, as corrected during U2's review.
- The affirmed 80% whole-repository floor and the no-staging deployment from `aidlc/spaces/default/memory/team.md`.
