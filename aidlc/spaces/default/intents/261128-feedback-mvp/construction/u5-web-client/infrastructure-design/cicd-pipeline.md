# CI/CD Pipeline — u5-web-client

**Upstream:** `infrastructure-specification.md`, `monitoring-design.md`,
`../nfr-design/performance-design.md` (NFR13.1–13.6, 13.45, 13.46),
`../nfr-design/security-design.md`, `../functional-design/functional-spec.md`,
`aidlc/spaces/default/memory/team.md` (Deployment, Testing Posture).

## The gate gains a test runner and a size assertion. Nothing else changes.

```
npm ci
npm run lint            # oxlint: react/rules-of-hooks, react/only-export-components
npm run test:coverage   # NEW — vitest + @vitest/coverage-v8, 80% lines and functions
npm run build           # vite build
node scripts/check-bundle.mjs   # NEW — the per-chunk gzip budget
python -m pytest backend/tests --cov=backend/app --cov-fail-under=80
```

Every line is blocking. `check.ps1` runs the same sequence, so the person's local gate and the
pipeline cannot disagree.

## What each new assertion buys

| Assertion | Fails when | The failure it prevents |
|---|---|---|
| `test:coverage` | a screen or primitive has no test, or coverage drops under 80% | the frontend contributing nothing to the floor, which is the state U1 recorded as A-11 |
| `check-bundle.mjs` | `index` > 200 KB gzip, or any route chunk > its budget | the 3D scene creeping back onto the entry path |
| `@axe-core/playwright` in the walkthrough | a contrast or focus failure | shipping a screen that fails the accessibility claim the spec makes |
| a 320 px viewport check | horizontal scroll | the responsive claim being a sentence |

## The test surface this Unit creates

| Layer | Runner | Count target |
|---|---|---|
| state functions | `vitest` | one per screen, five inputs each |
| primitives | `vitest` + `@testing-library/react` | `StateBlock`, `WindowedList`, `DataTable`, `ErrorBoundary` |
| screens | `vitest` + `jsdom`, stubbed `fetch` | one happy path and two failures per screen |
| walkthrough | `playwright` | sign in → dashboard → run → report → 320 px → keyboard |

The backend suite is untouched at 312 tests; the frontend goes from zero to a real suite in this
Unit, which is the only way `--cov-fail-under=80` over the repository can be honest.

## What the pipeline does not do

- **No screenshots.** A visual diff needs a baseline service this team does not have.
- **No e2e against production.** The walkthrough runs against a local build with the deployed API,
  so a broken deploy is caught by the post-deploy check rather than by a flaky test.
- **No new linter.** The team deferred formatter adoption past v1; the two configured Oxlint rules
  stay the whole style gate.

## Rollback

Revert the commit; Vercel rebuilds. The SPA holds no state and no migration, so a revert is the
complete rollback.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.6 | NFR-P6 |
| NFR13.22 | NFR-RL7 |
| NFR13.42 | TS-U5-8 |
| NFR13.45 | NFR-A1 |

## Sources

- The existing gate in `check.ps1` and the floor in `team.md` > Testing Posture.
- The measured entry bundle (1,578,509 B raw ≈ 392 KB gzip) from `performance-design.md`.
