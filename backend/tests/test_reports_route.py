"""The report route: refusals, headers, the outcome line, and the reads (C4)."""

import logging
import re

import pytest
from fastapi.testclient import TestClient

from app.database import get_database
from app.main import create_app
from conftest import WORKSPACE_A


class RecordingQuery:
    def __init__(self, query, db, table):
        self._query = query
        self._db = db
        self._table = table

    def _wrap(self, result):
        if hasattr(result, "_filters") and hasattr(result, "_op"):
            return RecordingQuery(result, self._db, self._table)
        return result

    def __getattr__(self, name):
        attr = getattr(self._query, name)
        if name == "execute":
            def _execute():
                self._db.seen.append(
                    {
                        "table": self._table,
                        "op": self._query._op,
                        "filters": list(self._query._filters),
                        "limit": self._query._limit,
                        "count": self._query._count,
                        "columns": self._query._columns,
                    }
                )
                return attr()
            return _execute

        def _call(*args, **kwargs):
            return self._wrap(attr(*args, **kwargs))

        return _call


class RecordingDb:
    def __init__(self, db):
        self._db = db
        self.seen = []

    def table(self, name):
        return RecordingQuery(self._db.table(name), self, name)

    def __getattr__(self, name):
        return getattr(self._db, name)


def _seed(db):
    db.tables["import_runs"] = [
        {
            "id": "run-1a2b3c4d5e6f7890",
            "workspace_id": WORKSPACE_A,
            "state": "completed",
            "started_at": "2026-01-01T00:00:00+00:00",
            "finished_at": "2026-01-01T00:05:00+00:00",
            "files_read": 1,
            "rows_imported": 2,
            "rows_skipped": 0,
            "duplicates_skipped": 0,
        }
    ]
    db.tables["analysis_results"] = [
        {"id": "ar-1", "workspace_id": WORKSPACE_A, "run_id": "run-1a2b3c4d5e6f7890",
         "feedback_id": "fb-1", "sentiment": "positive", "sentiment_score": 0.8,
         "category": "Support", "key_phrase": "fast support"},
        {"id": "ar-2", "workspace_id": WORKSPACE_A, "run_id": "run-1a2b3c4d5e6f7890",
         "feedback_id": "fb-2", "sentiment": "negative", "sentiment_score": -0.7,
         "category": "Delivery", "key_phrase": "slow checkout"},
    ]
    db.tables["feedback_records"] = [
        {"id": "fb-1", "workspace_id": WORKSPACE_A, "text": "fast support",
         "submitted_at": "2026-01-01T00:00:00+00:00"},
        {"id": "fb-2", "workspace_id": WORKSPACE_A, "text": "slow checkout",
         "submitted_at": "2026-01-02T00:00:00+00:00"},
    ]
    return db


def _client(db):
    application = create_app()
    application.dependency_overrides[get_database] = lambda: db
    return TestClient(application)


# --- refusals ---------------------------------------------------------


def test_no_session_is_401(client):
    assert client.get("/api/reports/pdf").status_code == 401
    assert client.get("/api/reports/csv").status_code == 401


def test_an_unknown_format_is_422_before_any_read(client, owner_headers):
    response = client.get("/api/reports/xls", headers=owner_headers)

    assert response.status_code == 422
    assert "format" in response.text


def test_a_workspace_with_no_completed_run_is_409(client, owner_headers, caplog):
    with caplog.at_level(logging.INFO, logger="app.routes.reports"):
        response = client.get("/api/reports/pdf", headers=owner_headers)

    assert response.status_code == 409
    assert "Run analysis" in response.json()["detail"]["message"]
    line = next(r.getMessage() for r in caplog.records if "[report]" in r.getMessage())
    assert "outcome=refused" in line and "reason=no_run" in line


def test_a_denied_caller_is_logged_without_a_role(client, caplog):
    with caplog.at_level(logging.INFO, logger="app.routes.reports"):
        response = client.get("/api/reports/pdf")

    assert response.status_code == 401
    line = next(r.getMessage() for r in caplog.records if "[report]" in r.getMessage())
    assert "outcome=denied" in line
    assert "role=" not in line


# --- the happy paths --------------------------------------------------


def test_the_owner_downloads_a_pdf(client, owner_headers, fake_db, caplog):
    _seed(fake_db)

    with caplog.at_level(logging.INFO, logger="app.routes.reports"):
        response = client.get("/api/reports/pdf", headers=owner_headers)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert re.fullmatch(
        r'attachment; filename="[a-z0-9-]+-report-[0-9a-f]{8}-\d{4}-\d{2}-\d{2}\.pdf"',
        response.headers["content-disposition"],
    )
    line = next(r.getMessage() for r in caplog.records if "outcome=rendered" in r.getMessage())
    assert "facts=" in line and "bytes=" in line


def test_a_member_may_read_a_report(client, member_headers, fake_db):
    _seed(fake_db)

    assert client.get("/api/reports/csv", headers=member_headers).status_code == 200


def test_the_owner_downloads_a_csv(client, owner_headers, fake_db):
    _seed(fake_db)

    response = client.get("/api/reports/csv", headers=owner_headers)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert response.text.startswith("\ufeffsection,item,rank,label,value,unit,note")
    assert "-report-" in response.headers["content-disposition"]


# --- the metadata reads ----------------------------------------------


def test_the_count_is_one_read_with_limit_one(owner_headers, fake_db):
    _seed(fake_db)
    db = RecordingDb(fake_db)

    _client(db).get("/api/reports/pdf", headers=owner_headers)

    counts = [entry for entry in db.seen if entry["count"]]
    assert len(counts) == 1
    assert counts[0]["limit"] == 1


def test_no_read_of_feedback_records_is_unbounded(owner_headers, fake_db):
    _seed(fake_db)
    db = RecordingDb(fake_db)

    _client(db).get("/api/reports/pdf", headers=owner_headers)

    record_reads = [entry for entry in db.seen if entry["table"] == "feedback_records"]
    assert record_reads
    for entry in record_reads:
        assert entry["limit"] == 1, entry


def test_a_failing_count_read_degrades_and_still_answers(owner_headers, fake_db, caplog):
    _seed(fake_db)
    fake_db.fail_on("feedback_records", "select", RuntimeError("count blew up"))

    with caplog.at_level(logging.INFO, logger="app.routes.reports"):
        response = _client(fake_db).get("/api/reports/pdf", headers=owner_headers)

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")
    line = next(r.getMessage() for r in caplog.records if "outcome=degraded" in r.getMessage())
    assert "reason=count" in line


def test_a_failing_dashboard_read_is_503(owner_headers, fake_db):
    _seed(fake_db)
    fake_db.fail_on("import_runs", "select", RuntimeError("database down"))

    response = _client(fake_db).get("/api/reports/pdf", headers=owner_headers)

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "database_unavailable"


def test_the_filename_helper_strips_a_hostile_slug():
    from app.routes.reports import filename_for

    name = filename_for('x"\r\nSet-Cookie: a=b', "run-1a2b3c4d", "pdf", "2026-01-02")

    assert "\r" not in name and "\n" not in name and '"' not in name
    assert re.fullmatch(r"[a-z0-9-]+-report-[0-9a-f]{8}-\d{4}-\d{2}-\d{2}\.pdf", name)
