# Unit Test Instructions — u1-walking-slice

**Stage:** Code Generation · **Unit:** U1 · **Date:** 2026-11-29

## Runner

```ini
# backend/pytest.ini
[pytest]
testpaths = tests
addopts = -q --strict-markers
```

`pytest`, `pytest-cov` and `httpx` (for `TestClient`) are added to `backend/requirements.txt` in the same change that adds the first test — the team's posture says the runner arrives with the tests.

## Command

```
python -m pytest backend/tests -q --cov=backend/app --cov-report=term-missing --cov-fail-under=80
```

This is the backend half of the whole-repository floor. The frontend half arrives with the Unit that adds a frontend runner; the combined floor is verified at Build and Test.

## Fixtures

| Fixture | Provides |
|---|---|
| `app` | a FastAPI app with the routers mounted and a test database |
| `db` | a clean schema per test, with cascade enabled |
| `workspace_a`, `workspace_b` | two tenants, so every isolation test is real |
| `owner_session`, `admin_session`, `member_session` | a session per role in `workspace_a` |
| `csv_folder` | a good file, a file with malformed rows, a corrupt file, and a date-less file |
| `stub_provider` | a provider that returns fixed results, can be set to fail, and records the payload it received |

## Cases each file must carry

Every test file covers the happy path plus at least two error or edge cases. Named additions:

- `test_masking`: one case per pattern, plus a text with a customer name inside it, plus a payload assertion that no submitter field appears.
- `test_intake`: a file with only a text column (date-less dedupe), a re-run that imports nothing, and a corrupt file among good ones.
- `test_runs`: a second press during a run returns 409; a heartbeat older than 15 minutes yields `failed` with cause `stalled`; an all-duplicate run ends `completed`, not `completed_no_usable_records`.
- `test_scope`: a member of A reading B's record by id gets 404 or an empty list, never the row.
- `test_contract`: a member pressing run gets 403; an unauthenticated call gets 401; the public route is not part of this Bolt.

## What these tests must not do

- No test that passes regardless of the implementation.
- No test that reaches the real provider: `stub_provider` is injected.
- No test that depends on the demo seed data — that store is being removed.
