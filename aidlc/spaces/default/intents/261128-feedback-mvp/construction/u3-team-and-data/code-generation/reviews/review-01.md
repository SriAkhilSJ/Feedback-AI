**Reviewer:** aidlc-architecture-reviewer-agent

### Review

**Verdict:** READY
**Date:** 2026-11-29T17:05:00Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | backend/tests/test_records_export.py > RecordingQuery > execute | No test observes the page bound or the count's `limit(1)`. The recording double records `table`, `op`, `filters` and `count` — never `limit` — so the two tests cited as NFR11.1's and NFR11.4's proof still pass with `.limit()` removed (verified: with the bound disabled, paging still reads every id once and peak memory is 3.93 MB against a 32 MB bound over roughly 1.1 MB of CSV). The design's own stated measurement — "every `select` asked for at most 200 rows" — does not exist. | Record the `limit` the double was asked for and assert it on every page read, and add an assertion that the count query asked for exactly one row. | New |
| R-02 | Major | backend/app/routes/workspaces.py > delete_workspace | NFR-RL2 and NFR11.25 require a database failure to answer `503 database_unavailable`; the exception from the `DELETE` falls through to the generic handler and answers `500 internal_error` (verified: a failing double produces `500 {'detail': {'code': 'internal_error'}}` and the workspace remains). Nothing maps a database exception to `503`, no test covers it, and `traceability.json` marks NFR11.25 `OK`. | Map a database failure on the delete to `503 database_unavailable` in the shared envelope, add a test using the double's `fail_on`, and only then keep NFR11.25 as `OK`. | New |
| R-03 | Minor | aidlc/.../functional-design/functional-spec.md:116-117,126; aidlc/.../nfr-requirements/reliability-requirements.md > NFR-RL3 | BR10.11's correction was not carried to all its twins: the spec's rules line and its failure table still say a second attempt answers `404`, and NFR-RL3 says "the retry answers 404", while `rules.md`, `traceability.json` and `test_a_second_delete_finds_no_workspace_left` say `403 create_workspace`. | Correct both documents to the behaviour that happens, or state which of the two answers the product intends and make the code match. | New |
| R-04 | Minor | backend/app/routes/members.py > _refuse_the_owner | A 403 carrying `code: "invalid_input"` and `field: "member"` — the only 403 in the product that is not `forbidden` (verified: `403 {'code': 'invalid_input', 'message': 'The workspace owner cannot be demoted. ...', 'field': 'member'}`). NFR-S3 says a 403 body is a function of the caller's own role, and a client branching on `code` sees a validation failure where a permission refusal happened. | Raise it with the `forbidden` code, and assert the code in the owner-target tests. | New |
| R-05 | Minor | backend/tests, several "Verified by" cells | Cells describe checks that are not in the suite: NFR-S1's "no database read before the refusal" and its malformed/expired-token cases exist only for the export route and only as a bare 401, with no 401 test for `DELETE /api/workspaces/{id}`; NFR-S8's hostile workspace name (`"`, CR, LF, `;`) is never created; NFR-S12's "exemptions asserted to be exactly two" is not asserted (the scoping test inspects three tables). | Add the missing 401 test for the delete, make the filename defensively restricted so NFR-S8 is true by construction, and either assert the exemption count or record the check as partial. | New |
| R-06 | Minor | backend/app/services/records_export.py > stream_records, assert_exportable | Dead surface: `stream_records` takes a `slug` argument the route passes and the function never uses, and `assert_exportable` is defined, referenced in `traceability.json`, and never called. | Remove both, or use them; a function nothing calls is a claim nothing tests. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `python -m pytest backend/tests` | PASS (exit 0; 258 passed, 8 skipped in 17.87 s) | Green, and the skips are the `requires_test_db` SQL suite. `pytest.ini` already passes `-q`, so adding `-q` gives `-qq` and prints no summary line. |
| `python -m pytest backend/tests --cov=app --cov-report=term` | PASS (TOTAL 1837 statements, 84 missed, 95%; 258 passed, 8 skipped) | Matches the code summary's 95.32%. |
| `python -m compileall -q backend/app` | PASS (exit 0) | No syntax or import breakage. |
| Live PostgREST read: `.select("id", count="exact").limit(1)` | `count=454`, one row; filtered to `ws-ee13a9034ddd` → `count=28`, one row | The `count=` argument and `APIResponse.count` exist on the installed client (`postgrest 2.34.1`), so the ceiling's measurement is real and not a double-only shape. |
| Probe: recording double with `.limit()` disabled | `PAGE READS WITHOUT LIMIT: 2 (with the bound: 4)`; `PEAK WITHOUT LIMIT: 3.93 MB` | The suite cannot see the page bound — R-01 confirmed. |
| Probe: delete with a failing database | `500 {'detail': {'code': 'internal_error'}}`; `WORKSPACE STILL THERE: True` | The workspace survives, which is right; the status and code are wrong — R-02 confirmed. |
| Probe: owner-target refusal | `403 {'code': 'invalid_input', 'field': 'member'}` | R-04 confirmed. |

### Summary

The Unit is built as designed: the export's sequence matches the performance design step
for step, the ceiling refuses before the first byte, the neutraliser has one definition and
is re-exported, deletion is one statement with the cascade doing the rest, and the
membership rules are enforced and tested even though v1 cannot reach them. The suite is
green at 95% backend coverage and the live project carries the migration and a real export.

Two Major findings stand between the code and its own claims: the tests cannot see the page
bound they claim to prove, and a database failure on the delete answers `500` where the
reliability requirement says `503`. Four Minor findings are corrections that were not
carried to all their twins, a 403 with the wrong code, three "Verified by" cells describing
checks that do not exist, and two pieces of dead surface.

Zero Critical, two Major, four Minor: **READY** under the rubric, with R-01 and R-02 to be
closed in this Unit rather than deferred.

Hand-off: `_slug_for` now emits 16 hex, which closes u2-public-form's code-generation
finding R-08 (the open door refused every workspace that existed). `core/scope.py`'s new
`count` argument and `services/public_form.py`'s re-export left U1's and U2's behaviour
unchanged — the whole suite is green and their tests were not touched.
