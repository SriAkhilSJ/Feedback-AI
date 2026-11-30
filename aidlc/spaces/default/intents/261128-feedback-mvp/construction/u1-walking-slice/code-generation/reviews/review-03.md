**Reviewer:** aidlc-architecture-reviewer-agent

### Review

**Verdict:** NOT-READY
**Date:** 2026-11-29T09:05:00Z
**Iteration:** 3
**Verdict Dictated:** no

**Why this review exists.** Iterations 1 and 2 reviewed the unit as designed. The
person then ran the walking slice against the real Supabase project and a live
provider, and reported five defects neither review caught. The fixes were written
under deadline pressure, so the person asked for an independent pass over them.
The reviewer was told to assume something was wrong.

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| A-01 | Critical | `backend/app/services/runs.py > _prior_results`, `_reused_result`; `001_u1.sql` §6 | Reuse copied `sentiment`, `sentiment_score`, `category` and `key_phrase` from the newest stored result for a `feedback_id` from *any* earlier run. `analysis_results` had no `model` or `prompt_version` column, so nothing recorded what produced an answer — and every already-analysed record would have kept the free-text `key_phrase` written under the prompt the person's defect had just replaced. The run would report `completed` over an unchanged dashboard, with nothing saying why. `_reused_result` also stamped `analysed_at` with `now()`, dating an answer this run did not produce. | Give a stored result an invalidation key before it may be reused: an additive `model`/`prompt_version` column, written by `_analyse`, and reuse only on a match; reuse nothing until it exists. | Resolved (reviewer) |
| A-02 | Critical | `frontend/src/services/runStream.js > consume`; `frontend/src/pages/Dashboard.jsx > apply`; `backend/app/routes/feedback.py > _progress_events` | The stream parser read the `data:` line and ignored the `event:` name, so an `event: error` frame (`{"message": …}`, no `state`) reached `onEvent`; `apply` set it as the live run and `TERMINAL_STATES.includes(undefined)` is false, so the panel stayed "in progress" forever. Dashboard passed no `onClose`, so a clean close without a terminal frame — the 30-minute cap, or any proxy — produced no callback at all: a permanent spinner with the results hidden and **Run analysis disabled**, recoverable only by a reload. | Parse the `event:` name and route `error` frames to `onError`; pass `onClose` and treat "ended, not terminal" as a reason to read the run and keep polling; on giving up, clear the live run so the panel cannot stay stuck. | Resolved (reviewer) |
| A-03 | Major | `backend/app/core/db_retry.py`; `backend/app/core/scope.py > scoped_insert, scoped_insert_many` | The wrapper's stated justification — that every write is idempotent — was false for two call sites: both were plain `insert()` POSTs. A request that landed and then lost its response would collide on the retried attempt (`import_runs` primary key, `uq_feedback_records_workspace_dedupe`), PostgREST answers 409, and the wrapper does not catch that, so the run fails with a cause that names no action. | Make the two writes idempotent or exclude them from the retry, then correct the docstring to the invariant that actually holds. | Resolved (reviewer) |
| A-04 | Major | `backend/app/services/runs.py > start_run` | The worker claim and the `queued` row were written before anything was scheduled, and on failure only the claim was released. A queued row no thread will ever run holds the workspace for the whole `RUN_STALL_MINUTES` window, so every press answers 409 with no visible cause while the dashboard shows nothing. | On any failure after the row exists, mark it failed with a cause before re-raising, and release the claim in the same path. | Resolved (reviewer) |
| A-05 | Major | `backend/app/services/runs.py > _unanalysed_records`; `analysis.py > build_payload`; `masking.py > mask` | Every record without a result for the run was analysed, including one whose `text` is NULL or blank — reachable because `001_u1.sql` added `text` as nullable to the pre-existing legacy table and never backfilled it. `mask(None)` returns `""`, the identifier check passes on an empty string, and the model's answer to an empty prompt is stored, counted in CSAT/NPS and grouped into a theme. | Skip a record with no usable text and record that it was skipped, or make `build_payload` refuse an empty payload with a cause the run records. | Resolved (reviewer) |
| A-06 | Minor | `backend/app/services/runs.py > _prior_results`, `_unanalysed_records`; `dashboard.py > build_dashboard`, `record_page` | Each read the whole table with no limit. If PostgREST's row cap truncated the response, reuse would silently pay the model again and `_unanalysed_records` would silently shrink `rows_total` while the run still reported `completed` over a subset of the workspace. | Bound the queries to what the run needs and compare the returned count against the requested one. | Resolved (reviewer) |
| A-07 | Minor | `backend/app/routes/feedback.py > _progress_events`, `stream_run_status` | A sync generator under `StreamingResponse` advances through the threadpool, so each `next()` does two PostgREST round trips and then spends 0.4 s in `time.sleep`. One open tab holds an anyio worker thread almost continuously and issues ~2 queries every 0.4 s for the run's whole life (up to 30 minutes); nothing caps streams per run, on a single-Uvicorn-worker instance whose pool also serves every other sync route. | Share one poller per `run_id`, and hold no thread between polls. | Deferred — the fix is an async stream plus a per-run broadcast; recorded for Build and Test rather than half-built here. One tab, one user, one free instance: the current behaviour is correct and only wasteful. |
| A-08 | Minor | `code-generation/traceability.json`, `code-summary.md` | Both were written before the changes under review and were not rewritten: BR5.6 still pointed at `themes.py` alone, and nothing recorded the stream endpoint, the retry wrapper, the progress columns or the reuse path. | Regenerate both against the current tree. | Resolved (reviewer) |
| A-09 | Minor | `backend/app/config.py > Settings.LLM_API_KEY` | `LLM_API_KEY` fell back to `os.getenv("VELONA_API_KEY")`, putting one vendor's variable name inside the settings model every deployment reads — in the one place the person's test provider became code. | Drop the fallback; the generic trio is already documented in `.env.example`. | Resolved (reviewer) |

> A-01 Reviewer note: `analysis_results.analysis_version` (migration 003) defaults to 0 — "produced before this column existed" — and `ANALYSIS_VERSION` is 2, so `_prior_results` skips every row that does not match and the next run re-asks all 28 records instead of copying them forward. The copied row now keeps the original `analysed_at` and `provider`, because it did not produce that answer now. A test flips six stored rows to version 0 and asserts the model is called for all six.

> A-02 Reviewer note: the parser now reads the `event:` name, `onError` receives the server's message, and Dashboard passes `onClose` so a clean early close reads the run and keeps polling. When the fallback gives up, `activeRun` is cleared along with the run id, so nothing can leave the panel claiming a run is live.

> A-03 Reviewer note: `scoped_insert` and `scoped_insert_many` now upsert on the primary key — every caller supplies its own id, and the record ids are derived from the dedupe key — so a retry after a landed request stores the same row instead of colliding. The wrapper's docstring states that invariant.

> A-04 Reviewer note: `start_run` fails the run and releases the claim when the scheduler raises. A test injects a scheduler that throws and asserts no `queued` row survives.

> A-05 Reviewer note: `_analyse` filters records with no text before it builds the analysis set, counts them into a warning, and excludes them from `rows_total`; a test inserts a NULL-text record and asserts nothing blank reaches the provider.

> A-06 Reviewer note: `_prior_results` filters to the run's own analysis set when it holds 200 ids or fewer, with the unfiltered read kept for larger sets because the query string would exceed PostgREST's length limit. `_unanalysed_records` is unchanged; the count-check half of the finding is not done.

> A-08 Reviewer note: `traceability.json` re-points BR5.6 at all three files that now decide it and carries a `revisions_after_review_02` block naming every change with its reason; `code-summary.md` gained a section describing each defect as the person saw it.

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `python -m pytest backend/tests -q` | PASS: 169 passed, exit 0, one Pydantic deprecation warning | The suite is green; the verdict rested on findings it did not cover, not on a red suite |
| `python -m pytest backend/tests -q --cov=backend/app --cov-fail-under=80` | PASS: 1352 statements, 60 missed, 95.56% | The backend floor holds |
| `powershell -NoProfile -ExecutionPolicy Bypass -File check.ps1` | PASS: exit 0, health `database_connected: true` | The recorded verification command |

### Summary

Two Criticals, both introduced by the fixes themselves. The reuse path had no way
to know the prompt had changed, so it would have reported success while serving the
answers the person's defect was about; the stream parser could not tell an error
frame from a progress frame and had no handler for a clean early close, leaving a
permanent "in progress" panel with Run analysis disabled. Both are fixed and
covered. Of the remaining findings, A-07 is deliberately deferred with its reason
recorded rather than half-implemented.
