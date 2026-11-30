# CI Configuration

**One pipeline, one gate, one command.** `.github/workflows/ci.yml` runs on every push to `main`
and every pull request, and it is the same sequence `check.ps1` runs locally — so a green local run
means a green pipeline, and neither can drift from the other without someone changing both.

| Job | Steps | Why it is a separate job |
|---|---|---|
| `backend` | compileall → `pytest --cov-fail-under=80` | Python and Node caches are different, and a backend red should not wait for a Node install |
| `frontend` | lint → build → `test:coverage` → `check:bundle` | the build is a gate in its own right: a bundle that exceeds its budget must fail before tests are read |
| `gate` | needs both | a required status check can name one job; `gate` is that name |

## Triggers, and why the release shares them

| Trigger | What runs | Consequence |
|---|---|---|
| `pull_request` | both jobs, the `gate` job | a PR cannot merge with a red check |
| `push` to `main` | the same jobs | the merge itself re-runs them — Render and Vercel deploy on this push, so the pipeline is the last thing between a commit and production |

There is no staging tier (the team's decision): the gate before the merge is the only gate, which is
why every assertion is blocking rather than advisory.

## Caching and speed

| Cache | Key |
|---|---|
| pip | `backend/requirements.txt` |
| npm | `frontend/package-lock.json` |

`concurrency` cancels a superseded run on the same ref, so a force-push sequence does not queue four
pipelines. A full run is a few minutes: the backend suite is 12 s warm, the frontend suite 7 s, and
the build 2 s.

## What the pipeline deliberately does not do

- **No deploy job.** Deploy is the host's: a merge to `main` redeploys Render's Blueprint and
  rebuilds Vercel. A second deploy path would be a second way to release, and the team has one.
- **No Playwright job yet.** The walkthrough needs a browser binary and real credentials; it is
  written (`frontend/e2e/`) and not wired, and `test-results.md` says so rather than implying it.
- **No security scanner.** No dependency scanner is configured; the security controls are asserted
  in the suite (`security-test-instructions.md`), and adding a scanner is a separate decision.
- **No database service.** The 8 `requires_test_db` tests skip. Adding a Postgres service container
  would close them and is the highest-value addition to this pipeline.

## Secrets

The pipeline needs none: the backend suite uses the in-memory double and a stub provider, and the
frontend suite mocks the API client. A test that needed a live key would be a test that fails for
whoever does not have one.

## What this stage read

Each Unit's `code-summary.md` supplied the numbers this pipeline gates on — 312 backend tests at
94.72%, 49 frontend at 98%, the 169 KiB entry chunk — and `build-and-test-summary.md` supplied the
verdict and the four unmeasured targets. `test-results.md` supplied the eight named skips, which is
why the pipeline comments say a skip is not a pass.

## What a person sees when it fails

| Failing job | Meaning | Fix |
|---|---|---|
| `backend` | a route, a rule or a migration's assumption broke | read the pytest tail; the failure names the test |
| `frontend` lint | a hook rule or an export shape | the Oxlint message |
| `frontend` build | a syntax or import error | the Vite error |
| `frontend` tests | a state, a primitive or the client changed | the vitest name |
| `frontend` budget | the entry chunk grew past 200 KiB | move code behind a lazy route; do not raise the budget |
