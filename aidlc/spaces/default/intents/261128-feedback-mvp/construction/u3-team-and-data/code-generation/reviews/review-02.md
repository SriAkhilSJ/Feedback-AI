## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-11-29T17:10:14Z
**Iteration:** 2
**Verdict Dictated:** no

### Findings

**Prior findings**

| ID | Now | Status | Severity | Note |
|---|---|---|---|---|
| R-01 | Fixed | Closed | Major | The page bound is now observable and asserted. `RecordingQuery` records `limit` (`backend/tests/test_records_export.py:59`) and `test_every_page_read_asks_for_at_most_the_page_size` asserts `entry["limit"] == 2` on every `feedback_records` select. Probed by removing `.limit(_page_size())` from `_rows` (`backend/app/services/records_export.py:114`): the test FAILED, reporting two page reads both with `limit: None` and a whole-table second read. Restored, and the suite is green again. The count's bound is asserted too: `test_the_count_is_one_read_with_no_row_body` asserts `counts[0]["limit"] == 1`, and removing `.limit(1)` from `count_records` makes that test FAIL. |
| R-02 | Fixed | Closed | Major | `delete_workspace` maps a store failure to `503 database_unavailable` (`backend/app/routes/workspaces.py:193`, code from `core/errors.py:70`), and `test_a_database_failure_on_the_delete_is_503_and_keeps_the_workspace` asserts the status, the code, the workspace's survival and the `outcome=failed reason=RuntimeError` line. Probed by replacing the mapping with a bare `raise`: the test FAILED with the `RuntimeError` escaping to the generic handler. The `except` cannot swallow anything it should not — its body is the single `.delete().eq("id", ...).execute()` call, `_log_delete("deleted")` sits after the `try`, and the only failure it converts is a failure of that one statement, which is exactly what NFR-RL2 asks for. |
| R-03 | Still applies | Open | Minor | Four of the five locations were corrected — `functional-spec.md:116-119` (rules line), `functional-spec.md:128` (failure table), `rules.md:106` and NFR-RL3 (`reliability-requirements.md:18`) all now qualify the answer with `403 create_workspace` after the cascade. Two lines still say `404` with no qualification, both in the files this finding named: `nfr-requirements/reliability-requirements.md:62-63` ("If the response is lost, the retry is `404` (BR10.11)") contradicts NFR-RL3 at line 18 of the same file, and `functional-design/functional-spec.md:200` ("this Unit only guarantees the API answers 404 afterwards") says the same thing about the state after the last workspace is deleted. |
| R-04 | Fixed | Closed | Minor | `_refuse_the_owner` (`backend/app/routes/members.py:41-55`) now raises `AppError(403, "forbidden", ...)` with `field: "member"`. The code is asserted in `test_the_owner_cannot_be_demoted` and `test_the_owner_cannot_leave` (`detail.code == "forbidden"`). The removal-path test still asserts only the status, but it goes through the same helper whose code is proven on the other two paths, so the behaviour is covered rather than claimed. |
| R-05 | Still applies | Open | Minor | Two of its three parts are closed: `test_a_delete_with_no_session_is_401` exists (`backend/tests/test_contract.py:239`), and `filename_for` restricts to `[a-z0-9-]` by construction with a test that genuinely fails without it (probed below). The third part is not closed: NFR-S12's "the two exemptions matched by name and asserted to be exactly two" is still not asserted. `test_every_statement_this_route_issues_is_workspace_scoped` whitelists three tables and runs only an export, so a new unfiltered read on any other table — `memberships`, for instance, which this Unit reads through `scope` elsewhere — passes silently, and the delete half of NFR-S12's stated verification ("run an export **and a delete**") never runs. `traceability.json:124` still marks NFR11.17 `OK` against that test. |
| R-06 | Fixed | Closed | Minor | The dead surface is gone. `stream_records(db, session)` no longer takes a `slug` (`backend/app/services/records_export.py:135`), the route passes two arguments (`backend/app/routes/records.py:74`), and `assert_exportable` appears nowhere in `backend/` or in the record's artifacts. `traceability.json` mentions `stream_records` twice, both as target names for FR7.1 and NFR11.37, and both are accurate. |

**New findings**

| Severity | Location | Finding | Required action |
|---|---|---|---|

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `python -m pytest backend/tests -q` | PASS — 263 passed, 8 skipped, 1 warning in 18.49 s (re-run with `-o addopts=""` because `backend/pytest.ini` already passes `-q`, so the summary line is otherwise suppressed) | Green. The 8 skips are the `requires_test_db` SQL suite, unchanged from iteration 1. |
| `python -m pytest backend/tests --cov=app --cov-report=term` | PASS — TOTAL 1841 statements, 81 missed, **96%**; 263 passed, 8 skipped in 38.03 s | Above the 80% whole-repository floor the person affirmed, and one point above iteration 1's 1837/95%. |
| Probe: `.limit(_page_size())` removed from `_rows` | `FAILED tests/test_records_export.py::test_every_page_read_asks_for_at_most_the_page_size` — `assert 2 >= 3`, with both recorded reads carrying `'limit': None` | R-01's claim is real: the suite can now see the bound, and removing it fails. File restored. |
| Probe: `.limit(1)` removed from `count_records` | `FAILED tests/test_records_export.py::test_the_count_is_one_read_with_no_row_body` | The count's `limit` is genuinely asserted, not incidental. File restored. |
| Probe: `re.sub` removed from `filename_for` | `FAILED tests/test_records_export.py::test_a_hostile_slug_cannot_split_the_response_header` (`'\r' not in 'x"\r\nset-c...'`) | NFR-S8 is true by construction and the test would catch its removal. File restored. |
| Probe: `503` mapping replaced with a bare `raise` | `FAILED tests/test_contract.py::test_a_database_failure_on_the_delete_is_503_and_keeps_the_workspace` — `RuntimeError: connection dropped` escaped to the generic handler | R-02's behaviour is enforced by the test, not merely present in the code. File restored. |
| Restore check: `git status --porcelain` filtered to the touched files, plus a full-suite re-run | `M backend/app/routes/workspaces.py` and `?? backend/app/services/records_export.py` — byte-identical to the baseline listing taken before the first probe; `263 passed, 8 skipped` after restore | No probe residue. No probe file was created, so nothing needed deleting. |

### Summary

The two Major findings are genuinely closed, and closed in the strong sense rather than the cosmetic one: I disabled the page bound, the count's `limit(1)`, the filename's `re.sub` and the delete's 503 mapping one at a time, and the named test failed every time. R-04 and R-06 are closed by inspection and by repo-wide search. Zero Critical, zero Major, two Minor remain, so the verdict is **READY** under the rubric.

What is left is documentation and one coverage claim, not behaviour. `code-summary.md:8-13` says "the review's two Major and four Minor findings are closed" and that BR10.11's correction "reached its remaining twins"; neither is quite true yet, because two lines — `reliability-requirements.md:62` and `functional-spec.md:200` — still promise a `404` where the route answers `403 create_workspace`, and NFR-S12's exemption count is still unasserted while `traceability.json` marks NFR11.17 `OK`.

For the orchestrator before the unit checkpoint: nothing blocks the checkpoint on code grounds. If the two Minors are to be swept first, they are two one-line document edits plus either one widened test or an honest `OK (partial)` against NFR11.17 — and whichever route is taken, `code-summary.md:8-13` needs to say what actually closed, since it is the artifact the person reads at the gate.
