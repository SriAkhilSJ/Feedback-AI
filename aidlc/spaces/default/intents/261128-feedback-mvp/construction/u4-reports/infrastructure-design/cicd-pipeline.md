# CI/CD Pipeline — u4-reports

**Upstream:** `infrastructure-specification.md`, `monitoring-design.md`,
`../nfr-design/security-design.md`, `../nfr-design/performance-design.md`,
`../functional-design/functional-spec.md` (acceptance scenarios),
`aidlc/spaces/default/memory/team.md` (Deployment, Testing Posture).

## The gate is `check.ps1`, and this Unit adds three assertions to it

The pipeline already exists and already blocks: lint, production build, Python compile,
`pytest` with an 80% floor, and the `/health` probe. This Unit does not add a stage; it adds
what the existing stage must prove about a report.

| # | Assertion | Where it runs | What fails it |
|---|---|---|---|
| 1 | PDF and CSV both return `200` for a workspace with a completed run | pytest, `TestClient`, in-memory double | a route that 500s, a missing import, a router not registered |
| 2 | The produced PDF starts with `%PDF` and the CSV's first line is the header | pytest | a zero-byte or HTML-error body served as a document |
| 3 | A theme titled `reply to <support@example.com> please` and one titled `<b>unclosed` both yield `200`, and the CSV never contains `&amp;` | pytest | the reportlab markup hazard, or an escaper applied to the wrong surface |
| 4 | No record text, name or email appears in either document, and none in a captured log line | pytest | a composer or a log line that quotes a customer |
| 5 | One count read, two one-row date reads, no unbounded `feedback_records` read | pytest with a recording double | a read that PostgREST would cap |
| 6 | Peak memory under 64 MB for a 500-theme document; composition under 200 ms | pytest | a regression in the fact list or the flowable count |
| 7 | The report's own coverage: every BR11 rule has at least one test | `pytest --cov`, reviewed at Build and Test | a rule designed and not built |

## Pipeline shape, unchanged

```
push to main
  → npm run lint (frontend, oxlint)
  → npm run build (vite)
  → python -m compileall backend/app
  → python -m pytest backend/tests --cov=app --cov-fail-under=80
  → /health probe if the API is running
  → merge deploys: Render rebuilds the Blueprint, Vercel rebuilds the SPA
  → post-deploy: /health, then one real PDF and one real CSV (monitoring-design.md)
```

## What this Unit does not add to the pipeline

- **No PDF diffing or golden files.** A document whose bytes change with the generation time
  cannot be compared byte for byte, and a visual diff is a tool this team does not have. The
  tests assert facts, not pixels.
- **No new linter.** The team deferred formatter adoption past v1 (`team.md` > Code Style);
  Python stays under `compileall` and the test suite.
- **No load test.** NFR12.1's p95 is deferred by name, and a load generator on a free
  instance measures the instance, not the code.

## The two failure modes the gate must catch, in order of likelihood

| Failure | Caught by | Without this assertion |
|---|---|---|
| A customer-written title breaks the PDF | assertion 3 | a 500 in production, discovered by a person |
| The report disagrees with the records export about how many records exist | assertion 5 | two numbers for the same workspace, in two files |

## Rollback in the pipeline

A revert commit, redeployed by the same path. Nothing this Unit adds is stateful, so a
revert needs no migration down and leaves no orphan.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.11 | NFR-S5 |
| NFR12.20 | NFR-RL5 |
| NFR12.1 | NFR-P1 |

## Sources

- The existing gate in `check.ps1` and the coverage floor in `aidlc/spaces/default/memory/team.md`.
- The acceptance scenarios in `../functional-design/functional-spec.md`, which are the
  source of assertions 1–4.
- The row-cap hazard from `../nfr-design/scalability-design.md` (assertion 5).
