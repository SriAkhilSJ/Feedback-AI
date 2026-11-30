"""The three additive C7 fields the report needs (D1)."""

from app.services.dashboard import build_dashboard
from conftest import WORKSPACE_A

from support.fake_db import FakeDB


def _db(runs):
    return FakeDB(
        tables={
            "import_runs": runs,
            "analysis_results": [],
            "recommendations": [],
            "trend_points": [],
            "import_run_files": [],
        }
    )


def _run(run_id, finished, started=None):
    return {
        "id": run_id,
        "workspace_id": WORKSPACE_A,
        "state": "completed",
        "started_at": started or finished,
        "finished_at": finished,
        "files_read": 1,
        "rows_imported": 1,
        "rows_skipped": 0,
        "duplicates_skipped": 0,
    }


def test_the_run_window_comes_from_the_run_row(owner_session):
    db = _db([_run("run-1", "2026-01-01T00:05:00+00:00", "2026-01-01T00:00:00+00:00")])

    payload = build_dashboard(db, owner_session)

    assert payload["startedAt"] == "2026-01-01T00:00:00+00:00"
    assert payload["finishedAt"] == "2026-01-01T00:05:00+00:00"


def test_the_predecessor_is_the_run_that_finished_before(owner_session):
    db = _db(
        [
            _run("run-1", "2026-01-01T00:05:00+00:00"),
            _run("run-2", "2026-01-02T00:05:00+00:00"),
        ]
    )

    payload = build_dashboard(db, owner_session)

    assert payload["runId"] == "run-2"
    assert payload["previousRunId"] == "run-1"


def test_a_first_run_reports_an_explicit_null_not_a_missing_key(owner_session):
    db = _db([_run("run-1", "2026-01-01T00:05:00+00:00")])

    payload = build_dashboard(db, owner_session)

    assert "previousRunId" in payload
    assert payload["previousRunId"] is None


def test_no_completed_run_still_carries_the_three_keys(owner_session):
    payload = build_dashboard(_db([]), owner_session)

    assert payload["runId"] is None
    assert payload["startedAt"] is None
    assert payload["finishedAt"] is None
    assert payload["previousRunId"] is None


def test_the_dashboard_route_serves_the_new_fields(client, owner_headers, fake_db):
    fake_db.tables["import_runs"] = [
        _run("run-1", "2026-01-01T00:05:00+00:00"),
        _run("run-2", "2026-01-02T00:05:00+00:00"),
    ]

    body = client.get("/api/dashboard", headers=owner_headers).json()

    assert body["startedAt"] == "2026-01-02T00:05:00+00:00"
    assert body["previousRunId"] == "run-1"
