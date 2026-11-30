# CI/CD Pipeline — u1-walking-slice

**Stage:** Infrastructure Design · **Unit:** U1 · **Date:** 2026-11-29
**Sources:** `inception/practices-discovery/team-practices.md` (`## Deployment`, `## Testing Posture`), `nfr-requirements/performance-requirements.md`, `nfr-design/security-design.md`

## Scope of this Bolt's pipeline

A minimal check on push and pull request, running the same checks the person runs locally, so the first green build means what it claims. The full pipeline — caching, a matrix, deployment gating — is the `ci-pipeline` stage later in this intent.

## Pipeline

```yaml
name: check
on:
  pull_request:
  push:
    branches: [main]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11.9" }
      - uses: actions/setup-node@v4
        with: { node-version: "20" }
      - name: Install backend dependencies
        run: pip install -r backend/requirements.txt
      - name: Install test dependencies
        run: pip install pytest pytest-cov httpx
      - name: Backend syntax
        run: python -m compileall -q backend/app
      - name: Backend tests with coverage
        run: python -m pytest backend/tests -q --cov=backend/app --cov-report=term-missing --cov-fail-under=80
      - name: Frontend dependencies
        run: npm --prefix frontend ci
      - name: Frontend lint
        run: npm --prefix frontend run lint
      - name: Frontend production build
        run: npm --prefix frontend run build
```

## What the coverage step actually enforces

`--cov=backend/app --cov-fail-under=80` measures **backend lines only**. The team's affirmed floor is the whole repository, backend and frontend. So:

- **Now:** the step enforces the backend floor and fails a regression there.
- **When the frontend tests exist** (the Unit that adds them brings `vitest` and `@playwright/test`), a second step enforces the frontend floor. The frontend has no runner today, so a job that ran nothing would be a green light with no evidence.
- **The whole-repository floor is verified at `build-and-test`**, where the two halves are added together and the combined number is recorded.

This document does not claim the pipeline meets the whole-repository floor today; it claims it meets the backend half and says when the other half arrives.

## Does this gate the release?

Only if it is enforced. A merge to `main` is the production release and Render and Vercel deploy on that push, so a pipeline that merely reports after the push gates nothing.

- **Required:** enable branch protection on `main` with this job as a required status check. Then a red job blocks the merge, which is the only point before production.
- **Direct pushes:** branch protection must also require a pull request, or a direct push reaches production unfiltered. With one builder the PR is a formality, but it is the formality that makes the check real.
- **Locally:** `check.ps1` runs the same lint, the backend compile and the tests before a push, with the health probe added when the API is running. That probe is deliberately not a CI step, because CI has no live instance.

## What it does not do

- **It does not deploy.** Render and Vercel deploy on the merge, by their own integrations.
- **It does not run integration tests against a live database.** The tests use `TestClient` with a fixture; a live-database job belongs to the later pipeline stage.
- **It does not run the browser walkthrough.** That needs a person, and it is the check that decides whether the Bolt ships.

## Failure behaviour

A red job blocks the merge, and a merge is a production release. Because the revert is the only rollback, a red job is the last thing standing between a defect and production — which is why it runs the same checks the person runs locally, not a narrower set.
