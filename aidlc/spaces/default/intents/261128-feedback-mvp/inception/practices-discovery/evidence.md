# Evidence

**Stage:** Practices Discovery · **Date:** 2026-11-28 · **Scope:** `mvp`
**Project type:** Brownfield (`aidlc-state.md` — Project Type: Brownfield, from workspace scan)
**Commit examined:** `d43b96afe2f96f8129de6bdde31e0066feed92c6` (`docs: record the live Render API URL`)
**Collaborators:** none — the collaborators switch is off for this scope, so the lead drafted alone and no spoke contribution exists.

Every practice in `team-practices.md` is either **observed** in the repository, **inferred** from it, **proposed** as a commitment the repository does not yet meet, or **stated** by the person in the interview. This file names which, and why. The interview answers are authoritative and override every inference below.

## What I inspected

| Source | What it gave |
|---|---|
| `aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/code-structure.md` | Repository layout, file classification, the code-pattern catalogue, naming conventions, the 0-test finding, cross-cutting structure concerns |
| `.../technology-stack.md` | Language and framework set, tooling actually present (Oxlint only), "CI/CD: None", version and reproducibility notes |
| `.../dependencies.md` | Dependency risk posture (no backend lockfile, good frontend lockfile), external services, the environment-variable contract, supply-chain monitoring absence |
| `.../code-quality-assessment.md` | Test coverage absence and its recommended baseline, linting/static analysis state, CI/CD absence, error-handling patterns, dead code, the technical-debt register |
| `.../architecture.md` | Two-host topology and the 317 MB reason for it, dual-store design, request pipeline (CORS only), key design decisions, the health-check weakness |
| `.../business-overview.md` | Business rules BR1.1–BR8.1 (the testable rule set), users and roles, scope boundaries |
| `inception/reverse-engineering/v1-feature-relevance.md` | Which scanned features survive into v1 and which are dropped; the instruction that Supabase is the store of record and the in-memory lists are demo scaffolding |
| `ideation/scope-definition/scope-document.md` | Must-have capability list, the dependency-first build order, "nothing later can be claimed until the step before runs on real data", no-exclusions rule |
| `ideation/feasibility/constraint-register.md` and `feasibility-questions.md` | The person's own answers: OpenAI-compatible provider, personal data masked, GDPR-grade assumed, deadline today, readiness judged by the person running the walkthrough |
| `aidlc/spaces/default/memory/org.md` | Framework defaults, used as suggested answers only, never as evidence of this team's practice |
| `render.yaml` | Render Blueprint: `rootDir: backend`, build `pip install -r requirements.txt`, start `uvicorn app.main:app`, health check `/health`, `PYTHON_VERSION 3.11.9`, `ENVIRONMENT production`, five `sync: false` secrets |
| `frontend/vercel.json` | Static SPA with a catch-all rewrite to `/index.html` |
| `DEPLOY.md` | The two-host split and its 317 MB cause, "connect the repository, select the `main` branch", "redeploy (`vercel --prod`, or push to `main`)", the env matrix, the CORS trap on a custom domain, the local-development path |
| `README.md` | Setup commands, the Supabase bootstrap ("paste `supabase_schema.sql` into the SQL editor"), the key-vs-attribute id convention, the upsert-not-insert rule, the eight-step evaluation walkthrough |
| `frontend/package.json` | Scripts (`dev`, `build`, `lint`, `preview` — **no `test`**), dependency set, no `engines` field |
| `frontend/.oxlintrc.json` | The complete lint configuration: two rules, `react/rules-of-hooks: error` and `react/only-export-components: warn` |
| `frontend/package-lock.json` | Frontend resolution is locked (v3) |
| `backend/requirements.txt` | 16 dependencies, every one a lower bound, no lockfile |
| `.gitignore` | `.env` and `.env.*` ignored with `!.env.example` whitelisted; `venv/`, `node_modules/`, `dist/`, `*.pdf`, `.vercel/` ignored; the AI-DLC local-file block |
| `start_all.ps1`, `start_backend.ps1`, `start_frontend.ps1` | Local launcher convention: venv-or-fail for the backend, `npm install` if `node_modules` is absent for the frontend, `--reload` and port 8000/5173 |
| Git history (`git log`, `git branch -a`, `git tag`) | 10 commits, all on `main`; `origin/HEAD -> origin/main`; no other local or remote branch; no tags; no merge commits; Conventional-Commit prefixes |
| Absence checks | No `.github/`, no `pyproject.toml`, `pytest.ini`, `tox.ini`, `setup.cfg`, `ruff.toml`, `.prettierrc*`, `Makefile`, or Python lockfile anywhere in the tree |

## Interview decisions (authoritative)

The person answered five questions after the draft above was written. These answers override the draft wherever they meet it.

| # | Question | Answer | Effect on the artifacts |
|---|---|---|---|
| Q1 | Thin end-to-end slice first? | Yes — prove the whole path end to end (sign in, choose a folder, run the analysis, see both views, download a report), then widen each part. | Confirms the walking-skeleton section. The section no longer reads as an inference: it is stated. The slice's steps are taken from the person's own wording, and the "then widen each part" clause was added to the after-skeleton line. |
| Q2 | Testing methodology? | A mix — scenarios written before the work, unit tests after it. | **Changed** from `test-after`. The structured field is now `- **Methodology**: custom`, with a `- **Methodology evidence**:` line explaining the mix, and `- **Ordering**:` is one explicit sentence: scenarios before implementation, unit and contract tests after each layer. The old ordering sentence described pure test-after and is gone. |
| Q3 | Coverage floor scope? | 80%, applied to the **whole repository**, not only new code. | **Changed.** The draft narrowed the framework floor to delta coverage against a 0% baseline and flagged that narrowing as needing sign-off. The person declined the narrowing: the floor is now whole-repository, backend and frontend, existing code included. This overturns the earlier draft text, the summary table row, and the "deviations" entry below. It is also the one interview answer promoted to a standing team rule in `discovered-rules.md`, because it is a gate on merging rather than a description of how work is sequenced. |
| Q4 | Release path? | Straight to production on merge to `main`; rollback is a revert of the commit. | Confirms the observed deployment shape as an affirmed decision rather than a fact awaiting approval. `## Deployment` now says the person affirmed it, and adds the consequence the revert-only rollback implies: a commit that cannot be cleanly reverted is a bad commit. Recorded in `discovered-rules.md` as a mandate (merge is the release, revert is the rollback) and a prohibition (no staging tier, no manual approval before production in this intent). |
| Q5 | Formatters and linters? | Left undecided; the affirmed default is to defer both until after v1, so the deadline is not spent on a reformatting pass. | **Changed, and recorded as a deferral rather than a practice.** The draft wrote Black, Prettier, Ruff and an extended Oxlint set into `## Code Style` as commitments for the first Bolt. All of that is now one explicit deferred decision: adoption is postponed until after v1, nothing in this intent adds a formatting-only commit, and the only automated style check is the `npm run lint` pass that already exists with its two rules. The language conventions in that section are kept but labelled as held by discipline, not enforced by a tool. The `## Deployment` pre-merge gate was corrected to match — it no longer promises a lint gate that does not exist. |

### What the draft got wrong, and why it is worth recording

Two of the five answers changed a written practice, and both changed it in the same direction: the draft resolved uncertainty by choosing the smaller, more achievable reading, and the person chose the larger one.

- The **coverage floor** went from "80% of what this intent touches, because the repository is at 0%" to "80% of the whole repository". The draft's reasoning was not wrong about the arithmetic — a 0% baseline over ~5,800 lines does make a whole-repository floor expensive — but it substituted the lead's judgement for the person's decision on a threshold that gates merges. The floor is now written as affirmed, and Build and Test verifies it.
- **Formatters and linters** went from "adopt in the first Bolt that touches formatting" to "defer until after v1". The draft treated a clean-diff argument as decisive; the person treated the deadline as decisive. The resolution is not a rejection of the tools — it is a dated postponement, and the practice section says so in those words so a later Bolt does not read the silence as a decision either way.

## Practice-by-practice evidence

### Way of Working

**Observed.** One branch, `main`, locally and on `origin`; ten commits in a straight line; no merge commits, no tags, no release branch. `DEPLOY.md` selects the `main` branch when the Render Blueprint is created and says "push to `main`" to redeploy, which makes `main` the deployment ref as well as the integration ref. Commit subjects follow Conventional Commits with optional scopes (`fix(config):`, `fix(issues):`, `docs:`). Commits land at real working cadence on one day (2026-11-27, nine commits across ~13 hours), each one small and single-purpose.

**Inferred.** Trunk-based development with direct commits to `main` and squash-merged short-lived Bolt branches — the squash/one-commit-per-Bolt part comes from the framework default in `org.md`, because the repository has no branch history to show it either way. The "no second-person sign-off" line is inferred from `constraint-register.md` C-10 ("Readiness is judged by the person alone… No external sign-off applies"), not from a stated review policy. The interview did not contradict any of it, and Q4's answer (straight to production on merge to `main`) is consistent with `main` being the only long-lived branch.

One correction follows from Q5: the review sentence used to describe the pre-merge gate as "lint, tests, production build". It now names the gate that will actually exist — the current Oxlint pass, the test suite, and a production build — because no new linter joins it in v1.

**Informing artifacts:** git history and refs; `DEPLOY.md`; `code-quality-assessment.md` §3 (CI/CD) and §10 (TD-7); `constraint-register.md` C-09, C-10, C-13; `scope-document.md` (no exclusions, build order).

### Walking Skeleton

**Stated (Q1)**, and previously inferred — the interview removed the inference. The person answered yes: prove the whole path end to end, then widen each part. The slice is their list: sign in, choose a folder, run the analysis, see both views, download a report.

The three converging facts that made the inference safe are still worth keeping, because they explain *why* the answer is yes: (1) the scope document's build order is dependency-first and states that nothing later "can be claimed until the step before it runs on real data"; (2) the existing repository has the full pipeline shape but breaks at every trust boundary (`code-quality-assessment.md` §11 item 6 records offline degradation as a real achievement while §5 item SEC-1 and SEC-2 record no enforced session and a trusted `workspace_id`), so the integration failures only appear when all four tiers are connected; (3) the deadline is today (`constraint-register.md` C-09), which makes early end-to-end proof worth more than early breadth.

The "widen one part at a time" clause in the after-skeleton line comes from the person's own word "widen each part"; it is not in the scope document, which only fixes the order.

**Informing artifacts:** the interview answer (authoritative); `scope-document.md`; `intent-capture/intent-statement.md` (via the constraint register's citations); `code-quality-assessment.md` §5 and §11; `architecture.md` (two-host topology, CORS coupling, hand-applied schema).

### Testing Posture

**Observed.** Zero tests: no test file, no runner, no `test` script in `package.json`, no coverage tool, no CI (`code-quality-assessment.md` §1, confirmed against `frontend/package.json` and the absence checks above). The only executable verification in the tree is `npm run lint` (two Oxlint rules) and the `/health` probe. The one clickable evidence of intent is the code-quality assessment's own recommended baseline, which names `pytest` + `pytest-cov`, `TestClient`, `vitest` + `@testing-library/react`, and Playwright.

**Stated (Q2) — methodology is `custom`, not test-after.** The draft inferred `test-after` from the absence of any runner, fixture or importable module without an import-time side effect (`data_store.py:48` seeds; `sentiment.py:9` downloads a corpus). That reasoning holds about the *unit* tests, and it is why unit tests still come after implementation. It does not describe the whole cycle: the person writes scenarios before the work — walkthrough steps, business rules BR1.1–BR8.1, and the boundary cases for the priority bands and trajectory thresholds — so the definition of "correct" exists before the code does. Scenarios first, unit tests after. Neither stock value describes that, which is why the structured field is `custom` with the mix spelled out in `- **Methodology evidence**:`.

**Stated (Q3) — the 80% floor is whole-repository.** The draft reinterpreted `org.md`'s `mvp` floor ("an 80% line-coverage floor and CI execution before merge") as delta coverage over the code this intent writes, on the grounds that a whole-repository floor over a 0% baseline of ~5,800 lines is unreachable in the window. The person declined that narrowing. `team-practices.md` now carries whole-repository 80% line coverage across backend and frontend, existing code included, and states plainly that it is a target this intent works toward and has to meet rather than a measurement that passes on an untouched tree. This is the largest of the interview-driven corrections, and it is recorded as one of the two Mandated rules in `discovered-rules.md`.

**Test types and tooling** remain inferred from the assessment's recommended baseline rather than observed — nothing in the tree implements them yet. The interview did not address them, so they stand as the plan the first test-writing Bolt executes.

**Informing artifacts:** `code-quality-assessment.md` §1 (including the recommended baseline and the BR1.1–BR8.1 rule set) and §3; `business-overview.md` (Business Rules table); `technology-stack.md` (resolved tooling); the interview answers Q2 and Q3 (authoritative); `org.md` (default posture, as a suggested answer).

### Deployment

**Observed, and now stated (Q4).** Two hosts, both push-triggered from `main`. `render.yaml` declares one free Python web service with a `/health` health check and five `sync: false` secrets; `frontend/vercel.json` is a pure static rewrite; `DEPLOY.md` documents the split, the env matrix, and that Render sleeps after 15 minutes. There is no staging environment, no environment-protection rule, no promotion step, no rollback automation (the code-quality assessment says rollback is "push a revert"). The database schema is applied by hand through the Supabase SQL editor (`README.md:107`), which is why the practice says schema-before-code and additive-only rather than describing a migration pipeline that does not exist.

The draft called this "the practice most likely to need the person's explicit confirmation". The interview supplied it: straight to production on merge to `main`, rollback is a revert of the commit. The practice section now states it as affirmed and draws the consequence the draft left implicit — with a revert as the only safety net, a commit that cannot be cleanly reverted is a bad commit, so changes stay additive and independent enough to unwind. The prohibition that follows (no staging tier, no manual approval before production) is in `discovered-rules.md`.

The pre-merge gate itself still does not exist. It is written as a commitment the `ci-pipeline` stage owes, and the practice section says so in as many words rather than implying a pipeline is already running. Q5 trimmed what the gate will contain: the existing Oxlint pass, the test suite, a production build — no new linter or formatter.

The `/health` caveat (200 is not a pass, because `database_connected` reflects client construction rather than a query) comes from `code-quality-assessment.md` §3 and `architecture.md`.

**Informing artifacts:** the interview answer Q4 (authoritative); `render.yaml`; `frontend/vercel.json`; `DEPLOY.md`; `README.md` (Supabase bootstrap); `.gitignore` (secret handling); `architecture.md` (topology, health-check weakness, single-worker consequence); `dependencies.md` (environment-variable table, absent monitoring); `constraint-register.md` C-10.

### Code Style

**Observed.** Python `snake_case`/`PascalCase`/`UPPER_SNAKE`, verb-first handlers, hints on signatures, docstrings on every public service method, and inline comments that carry decisions — all documented in `code-structure.md` ("Naming Conventions", "Code Patterns") and praised in `code-quality-assessment.md` §2 and §8. JavaScript `camelCase`/`PascalCase` with matching file names, `SCREAMING_SNAKE` module constants, Tailwind-inline styling with the `brand`/`navy` palette, no CSS modules or styled-components. Identifier prefixes (`ws-`, `ds-`, `fb-`, `iss-`, `rec-`) with `TEXT` application keys and `UUID` auth columns, documented in `README.md:119`. The lint surface really is two Oxlint rules, and there is no Python linter, formatter or type checker at all.

**Deferred (Q5).** The draft proposed Black + Prettier, Ruff, the Oxlint correctness set and a formatting-only commit as commitments for the first Bolt, on the strength of `code-quality-assessment.md` §11 item 8 (the conventions are held consistently by discipline) and §6 / DEAD-8 ("A linter would have caught all of these"). The person left the choice undecided and the affirmed default is to postpone all of it until after v1, so that the deadline is not spent on a reformatting pass across the existing tree. `team-practices.md` records that as a **deferred decision, not an adopted practice**: no formatting-only commit in this intent, no new style gate in the pre-merge pipeline, and the only automated check is the `npm run lint` that already exists.

What survives the deferral is the observed convention itself — naming, type hints, docstrings, decision-carrying comments, identifier prefixes, Tailwind palette, and the "no `except Exception: pass`" rule — because those describe how the code is already written and cost nothing to keep. They are labelled as held by discipline until a linter arrives after v1. The "content-derived identifier" rule is inferred from the md5 comment in `issue_detection.py` and from DATA-5 in the assessment, which records second-granular timestamp collisions as live defects.

"No TypeScript, no Next.js" is not inferred from taste — it is `constraint-register.md` C-01, the person's own answer.

**Informing artifacts:** the interview answer Q5 (authoritative); `code-structure.md`; `technology-stack.md` (§ Frontend Stack Detail → Lint; § Languages); `code-quality-assessment.md` §2, §6, §8, §10 (TD-22, TD-24); `dependencies.md` (frontend toolchain); `frontend/.oxlintrc.json`; `frontend/package.json`; `README.md` (key/attribute conventions); `constraint-register.md` C-01.

## Summary: what is observed, inferred, proposed, or stated

| Practice as written | Status | Basis |
|---|---|---|
| Integration branch is `main` | Observed | `git branch -a`, `git log`; `DEPLOY.md` |
| Trunk-based, no long-lived branches | Observed | 10 commits, one branch, no tags, no merge commits |
| Squash-merge a Bolt branch into `main` | Inferred (framework default) | `org.md`; nothing in the repo contradicts it |
| Conventional Commit prefixes | Observed | All ten commit subjects |
| No second-person sign-off | Inferred | `constraint-register.md` C-10 |
| Walking skeleton first, verified by the walkthrough, then widen | **Stated** (Q1) | Interview answer; consistent with `scope-document.md` and C-09 |
| Methodology: `custom` — scenarios before, unit tests after | **Stated** (Q2) | Interview answer; replaces the draft's inferred `test-after` |
| 80% whole-repository coverage floor | **Stated** (Q3) | Interview answer; replaces the draft's delta-coverage narrowing |
| Test types and tooling | Inferred from a recommendation, not a practice | `code-quality-assessment.md` §1 recommended baseline |
| Deploy on merge to `main`, straight to production, revert to roll back | Observed and **stated** (Q4) | `render.yaml`, `DEPLOY.md`, `frontend/vercel.json`; interview answer |
| Pre-merge CI gate (existing Oxlint, tests, build) | Proposed — does not exist | `code-quality-assessment.md` §3, TD-7 |
| Formatter and linter adoption deferred until after v1 | **Deferred decision** (Q5) | Interview answer; replaces the draft's proposal to adopt in the first Bolt |
| Schema before code, additive only, applied by hand | Inferred | `README.md:107`; `technology-stack.md` (no migration tooling); DATA-13 |
| Secrets only in host env vars, `.env` ignored | Observed | `render.yaml` `sync: false`; `.gitignore` |
| Naming, docstrings, decision-carrying comments, Tailwind palette, id prefixes | Observed, held by discipline | `code-structure.md`; `code-quality-assessment.md` §2, §8; `README.md:119` |
| No `except Exception: pass` | Proposed — counters an observed pattern | `code-quality-assessment.md` §4 Patterns A–C, §10 TD-12 |
| Content-derived identifiers, not `hash()` or bare timestamps | Inferred from an observed good decision and an observed defect | `issue_detection.py` comment; `code-quality-assessment.md` DATA-5, SEC-9 |
| No TypeScript, no Next.js | Observed constraint | `constraint-register.md` C-01 |
| Coverage floor and deploy-on-merge carried as standing rules | **Stated** (Q3, Q4) | `discovered-rules.md` |

## Deviations from the defaults in `org.md`

1. **Deployment is not "deploy on merge to staging, then gated production."** There is no staging tier and no manual production approval; `main` deploys production on merge. This was the draft's biggest open question and the person affirmed it (Q4), so it is now a recorded decision rather than a fact awaiting confirmation, and the prohibition on adding a staging tier is in `discovered-rules.md`.
2. **The integration branch matches the default (`main`),** so there is nothing to reconcile there.
3. **The 80% coverage floor is applied to the whole repository, not as delta coverage.** This *matches* the default wording rather than deviating from it — the draft's narrowing was the deviation, and Q3 removed it.
4. **`discovered-rules.md` now carries rules.** The draft left both sections at `None.` because the interview had not run. Q3's coverage floor and Q4's release path are stated hard constraints, so they are recorded there; the product and security constraints stay in the constraint register so that each constraint has one home.
5. **Code Style departs from the default by having no configured formatter or linter** for this intent. `org.md` assumes a formatter and a linter configured at the repo root. Here both are deferred until after v1 by explicit decision (Q5), with only the pre-existing Oxlint pass active.

## Open points the interview did not settle

These are not blockers; each is a decision a later stage can take with the information it has.

- **Test types and tooling are still a plan, not a practice.** No runner, fixture or CI job exists. The first Bolt that writes a test brings its runner with it, in the same change, as `## Testing Posture` says.
- **Whether the coverage floor includes the frontend as well as the backend is answered by "whole repository"** — it does — but *how* frontend coverage is measured (V8 or Istanbul via `vitest`) is a tooling detail for the first frontend test Bolt.
- **Whether the backend gets a lockfile in this intent** (TD-14) was not asked. It sits at the boundary of Deployment and Code Style and can be decided when a Bolt touches dependency resolution.
- **Pre-merge gate strength** was not asked directly. It follows from Q3 and Q4: the floor and the release path only work if a red suite blocks the merge, so `## Testing Posture` and `## Deployment` both say it does.

## Unresolved uncertainty

- **Squash-merge is a framework default, not an observed choice.** The repository has never hosted a branch, so nothing shows how a branch would be merged. Recorded as inferred, not observed.
- **"No second-person sign-off" is inferred from a delivery constraint** (C-10, readiness judged by the person), not from a stated review policy. It may be an artefact of this deadline rather than how the team works.
- **A whole-repository 80% floor over ~5,800 lines in a single-day deadline is an ambitious commitment.** It is written as the person decided it and not softened here. If Build and Test cannot meet it, that is a signal to raise rather than a reason to reword this file — the framework is explicit that a coverage floor may not be weakened to make a step pass.
- **The formatter and linter deferral has no review date.** "After v1" is the decision; nothing in this repository will schedule it, so a later practices-discovery run should pick it up explicitly rather than assume it lapsed.
- **Local Python is 3.10.9, Render is pinned to 3.11.9, and the README says 3.10+.** No practice was written about version pinning.
- **The repository is a single builder's history over roughly one day.** Cadence, branch discipline and review habits may therefore be under-determined by the evidence, and the person's account outranks every inference in this file — which is exactly what the interview was for.
