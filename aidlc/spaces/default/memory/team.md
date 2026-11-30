# Team-Level Rules

> This team's affirmed practices and corrections. Loaded after `org.md` as
> strict-additive guidance.
> Populated by the practices-discovery affirmation gate. Edit at the gate,
> not directly.

## Way of Working

We work trunk-based. `main` is the only long-lived branch, it is what both hosts
deploy from, and our history is a straight line with no merge commits, no release
branches and no tags.

- **Integration branch**: main

- **Branching**: work lands on `main`. A Bolt may be built on a short-lived branch
  created by AI-DLC's Construction worktree and squash-merged back into `main` as
  one commit named by the Bolt; that branch is discarded after the merge. We keep
  no long-lived feature, release or hotfix branches, and no environment branches.
- **Commit granularity**: one logical change per commit, in the prefix convention
  already in use — `feat:`, `fix:`, `docs:`, optionally scoped, as in
  `fix(config): stop production startup crash on ALLOWED_ORIGINS`.
- **Review**: this is a single-builder project, so there is no second-person
  sign-off in the loop. The pre-merge gate (the existing Oxlint check, the test
  suite, and a production build) is the review substitute, which is exactly why it
  has to be real and blocking rather than advisory.
- **Scope discipline**: nothing on the Must list is dropped or thinned without the
  person saying so. The walkthrough is the only priority order, and a step counts
  only once it runs on real data.

## Walking Skeleton

Yes, and the person stated it directly: prove the whole path end to end first, then
widen each part. The first Unit is that thin slice, and we claim no later Unit until
it works on real data.

- **First slice**: sign in → choose a folder → run the analysis → see both views →
  download a report. Every tier is inside it: the Vercel SPA, the Render API,
  Supabase Postgres, and the analysis call.
- **Why**: the deadline is today, and the repository already proves the pipeline
  shape while failing at every trust boundary — no enforced session, no tenant
  scoping, no tests, no pipeline. A thin end-to-end pass surfaces the integration
  failures that only appear when all four tiers are connected (CORS origins, the
  provider key, a hand-applied schema) before we spend the window on breadth.
- **Verification**: the slice is done only when the person runs it and the
  walkthrough steps it covers pass with no visible error. A design document or a
  green build is not the demonstration.
- **After the skeleton**: widening follows the scope document's dependency order —
  workspace and data model → ingestion → analysis → dashboard → reports — and no
  later part of a step is claimed until that step runs on real data. Widen one part
  at a time, not all of them at once.

## Testing Posture

Tests are a first-class deliverable in every Bolt. This repository starts from zero —
no test file, no runner, no CI step — so the posture below is what we hold ourselves
to from the first Unit onward.

- **Methodology**: custom
- **Methodology evidence**: we use a deliberate mix, so neither `test-first` nor
  `test-after` describes us. Scenarios are written **before** the work: the
  walkthrough steps, the business rules BR1.1–BR8.1, and the boundary cases for the
  priority bands and the trajectory thresholds are written down as the acceptance
  scenarios a capability has to satisfy, before any implementation of it exists. Unit
  tests are written **after** the work: once a layer is implemented, its tests are
  written against the real code and run before the Bolt is done. The scenarios fix
  what "correct" means up front; the unit tests pin the implementation to it
  afterwards. This is also why the field is `custom` rather than one of the four stock
  values.
- **Ordering**: Write the scenarios for a Bolt before implementing it, then implement
  each of its layers, then write and run that layer's unit and contract tests before
  the Bolt is done.
- **Coverage floor**: 80% line coverage over the **whole repository** — backend and
  frontend alike, existing code as well as new — not delta coverage against the
  Construction baseline. The person affirmed whole-repository coverage explicitly,
  knowing the baseline is 0% across roughly 5,800 lines, so the floor is a target this
  intent works toward and has to be met rather than a measurement that passes on an
  untouched tree. Build and Test verifies the floor and may not lower it to make a
  step pass.
- **Test types**: unit tests for every business rule (BR1.1–BR8.1) plus boundary
  tables for the priority bands and the trajectory thresholds; FastAPI `TestClient`
  contract tests over every route with a happy path, a validation failure and a
  dependency-absent path; frontend tests for the two contexts' session-resolution,
  demo-fallback and tenant-switch behaviour; one headless walkthrough of the
  demonstration sequence.
- **Tooling**: `pytest` with `pytest-cov` and `TestClient` on the backend; `vitest`
  with `@testing-library/react` and `playwright` on the frontend. None of it is
  installed yet — the first Bolt that adds tests brings its runner with it, in the
  same change.
- **Rules**: every test file covers the happy path plus at least two error or edge
  cases; no test that passes regardless of the implementation; the suite runs before
  merge and a red suite blocks the merge.
- **The gap we carry**: there is no existing suite to keep green, so "the existing
  tests still pass" cannot be honoured for legacy code until that code is covered.
  When a regression is found, it is fixed together with the test that would have
  caught it.

## Guard Policy

<!-- Affirmed by the team. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless project.md or the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

We run one production environment per tier on two hosts, and a push to `main` is what
deploys it. The person affirmed this directly: straight to production on merge to
`main`, with no staging tier and no manual approval in between. That is why the gate
has to sit before the merge.

- **Topology**: the React SPA on Vercel, built by Vite from `frontend/`, with the
  SPA rewrite in `frontend/vercel.json`; FastAPI on a Render free web service
  declared in `render.yaml` (`rootDir: backend`, `uvicorn app.main:app`,
  `PYTHON_VERSION 3.11.9`, health check `/health`); Supabase for Postgres and Auth.
- **Trigger**: merge to `main`. Render redeploys the Blueprint and Vercel rebuilds
  the SPA. A push to `main` is a production release, and we treat it as one.
- **Rollback**: rollback is reverting the commit and pushing — one `git revert`, no
  blue/green, no canary, no staged promotion, no automated rollback trigger. Because
  the revert is the only safety net, a commit that cannot be cleanly reverted is a
  bad commit: keep changes additive and independent enough to unwind.
- **Pre-merge gate**: the `npm run lint` check that already exists, the test suite,
  and a production build must pass before a commit reaches `main`. The test suite and
  the pipeline that runs all three do not exist yet; the `ci-pipeline` stage of this
  intent creates them, and until it does the merge is manual — we say so rather than
  implying a gate we do not have. No new linter or formatter joins this gate in v1
  (see Code Style).
- **Post-deploy verification**: `GET /health` must return
  `{"status":"healthy","database_connected":true}`. A 200 alone is not a pass,
  because that field reports client construction rather than a query. Then the
  person runs the walkthrough. A deployment is not done until the walkthrough
  passes, not when the deploy command returns.
- **Configuration**: secrets live only in host environment variables — declared
  `sync: false` in `render.yaml`, set in the Render and Vercel dashboards. `.env`
  stays gitignored and `.env.example` is the documented contract. No secret in
  source, ever.
- **Two-host coupling**: `ALLOWED_ORIGINS` on the backend must list every frontend
  origin, and `VITE_API_BASE_URL` must equal `<api-host>/api`. A new frontend
  domain is a backend environment change, not a frontend-only change.
- **Database changes**: the schema is applied by hand in the Supabase SQL editor —
  forward-only, idempotent (`IF NOT EXISTS`, guarded enum creation). A schema
  change lands before the code that depends on it, and it is additive: a column or
  table is never dropped in the same release that stops writing to it.
- **Runtime limits we design for**: the free Render instance sleeps after 15
  minutes of idle, so the first request takes ~30 s; the process runs a single
  Uvicorn worker, so anything relying on process-local state is unreliable across
  restarts and must not be the store of record.

## Code Style

- **Formatter and linter adoption — deferred until after v1**: this is a deferred
  decision, not a practice we have adopted. Adopting Black, Prettier, or Ruff,
  extending the Oxlint rule set beyond its two current rules, and running any of them
  in the pre-merge gate are all postponed until after v1, so the deadline is not spent
  on a reformatting pass across the existing tree. Until then the only automated style
  check is `npm run lint` with the configuration already in `frontend/.oxlintrc.json`
  (`react/rules-of-hooks: error`, `react/only-export-components: warn`). Nothing in
  this intent adds a formatting-only commit, and no Bolt is blocked for a style
  violation no configured tool reports.
- **Python**: `snake_case` functions and variables, `PascalCase` classes,
  `UPPER_SNAKE` module constants, verb-first route handlers (`list_issues`,
  `update_recommendation`). Type hints on every new function's parameters and
  return value. A docstring on every public service method, stating its purpose
  and — where it matters — the shape of the rule it applies. Held by discipline
  until a linter is adopted after v1.
- **JavaScript**: plain `.jsx`/`.js` on Vite. No TypeScript and no Next.js: the
  delivery stack is fixed. `camelCase` values, `PascalCase` components with the
  file name matching the component name, `SCREAMING_SNAKE` module constants.
- **SQL**: `snake_case` tables and columns, `idx_<table>_<column>` indexes,
  `public.` qualification throughout.
- **Identifiers**: application-generated primary keys stay `TEXT` with the readable
  prefixes already in use (`ws-`, `ds-`, `fb-`, `iss-`, `rec-`, `rep-`); columns
  referencing `auth.users` stay `UUID`. An identifier that must survive a restart
  is derived from content, never from `hash()` or a bare second-granular timestamp.
- **Comments**: a comment records a decision or a failure mode, not the mechanics
  of the line beneath it. The `ALLOWED_ORIGINS` pydantic note and the
  md5-rather-than-`hash()` note are the standard we hold.
- **Styling**: Tailwind utility classes inline, with the `brand` and `navy` palette
  and the `glass`/`premium`/`glow` shadows from `tailwind.config.js`. No CSS
  modules, no styled-components, no second CSS framework.
- **Error handling**: no `except Exception: pass`. Catch what you can name, log
  what you cannot handle with enough context to find it again, and return a status
  the caller can branch on. Never substitute plausible-looking data for real data
  without saying so in the response.
## Forbidden

<!-- Team-specific forbidden patterns -->

## Mandated

<!-- Team-specific mandates -->

## Corrections

<!-- Self-learning loop appends here. -->
