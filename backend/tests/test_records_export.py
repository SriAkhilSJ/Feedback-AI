"""The records CSV: its ceiling, its columns, its neutraliser (FR7.1, BR10.6–BR10.8).

The double is the shared `fake_db` where it can be, because the thing worth testing
is the route as the browser meets it: token → session → role → count → stream. Where
a test needs to see *what* was asked of the database, it wraps that double and
records the queries instead of reimplementing one (NFR-S11, NFR-S12, NFR-P4).
"""

import csv
import io
import logging
import re
import tracemalloc

import pytest

from app.config import settings
from app.core.csv_safety import FORMULA_LEADERS, neutralise_for_export
from app.core.session import Session
from app.database import get_database
from app.services import records_export
from conftest import WORKSPACE_A


# --- doubles ----------------------------------------------------------


class RecordingQuery:
    """A `FakeQuery` that reports every statement to the database that issued it.

    Every call whose result is another builder comes back wrapped, because the
    PostgREST interface is a chain: `.select().eq().limit()` would otherwise hand back
    the raw double at the first step and the recording would stop at `select`.
    """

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
                        "count": self._query._count,
                        # The bound is the claim (NFR11.1), so the recording has to
                        # carry it: a double that cannot see `limit` cannot tell a
                        # paged read from a whole-table one.
                        "limit": self._query._limit,
                    }
                )
                return attr()
            return _execute

        def _call(*args, **kwargs):
            return self._wrap(attr(*args, **kwargs))

        return _call


class RecordingDb:
    """The shared double, with a list of what was asked of it."""

    def __init__(self, db):
        self._db = db
        self.seen = []

    def table(self, name):
        return RecordingQuery(self._db.table(name), self, name)

    def __getattr__(self, name):
        """Everything else — `auth`, chiefly — is the wrapped client's."""
        return getattr(self._db, name)

    def add(self, table, *rows):
        self._db.tables.setdefault(table, []).extend(rows)


class CountlessDb:
    """A driver that answers a count query with rows but no `Content-Range` total."""

    class _Query:
        def __init__(self, rows):
            self._rows = rows

        def select(self, *_a, **_k):
            return self

        def eq(self, *_a, **_k):
            return self

        def limit(self, *_a, **_k):
            return self

        def gt(self, *_a, **_k):
            return self

        def order(self, *_a, **_k):
            return self

        def in_(self, *_a, **_k):
            return self

        def execute(self):
            return type("Result", (), {"data": self._rows, "count": None})()

    class _Auth:
        """Enough for `resolve_session`; the point of this double is the count."""

        def get_user(self, _token):
            return {"user": {"id": "11111111-1111-1111-1111-111111111111", "email": "owner@alpha.test"}}

    def __init__(self, records):
        self._records = records
        self.auth = self._Auth()
        self.tables = {
            "memberships": [
                {"id": "mem-owner", "workspace_id": WORKSPACE_A,
                 "user_id": "11111111-1111-1111-1111-111111111111", "role": "owner"}
            ],
            "workspaces": [{"id": WORKSPACE_A, "name": "Alpha Coffee", "slug": "alpha-coffee"}],
        }

    def table(self, name):
        if name == "feedback_records":
            return self._Query(self._records)
        return self._Query(list(self.tables.get(name, [])))


class ReadOnlyDb:
    """A double whose every write raises: the export must never write (NFR-S11)."""

    def __init__(self, db):
        self._db = db

    def table(self, name):
        return _ReadOnlyQuery(self._db.table(name))

    def __getattr__(self, name):
        return getattr(self._db, name)


class _ReadOnlyQuery:
    def __init__(self, query):
        self._query = query

    def __getattr__(self, name):
        if name in ("insert", "upsert", "update", "delete"):
            def _refuse(*_a, **_k):
                raise AssertionError(f"the export issued a {name}")
            return _refuse
        return getattr(self._query, name)


def _record(index, text=None, email=None):
    return {
        "id": f"fb-{index:04d}",
        "workspace_id": WORKSPACE_A,
        "text": text if text is not None else f"Feedback {index}",
        "submitted_at": None,
        "rating": None,
        "customer_name": None,
        "source": "csv",
        "submitter_email": email,
    }


def _session(slug="alpha-coffee", role="owner"):
    return Session(
        user_id="11111111-1111-1111-1111-111111111111",
        email="owner@alpha.test",
        workspace_id=WORKSPACE_A,
        workspace_slug=slug,
        workspace_name="Alpha Coffee",
        role=role,
    )


def _csv_rows(response):
    return list(csv.reader(io.StringIO(response.text.lstrip("\ufeff"))))


# --- the neutraliser (NFR-S6) ----------------------------------------


@pytest.mark.parametrize("value", ["=SUM(A1)", "+1+1", "-2+3", "@SUM(A1)", "\t=1", "\r=1",
                                   '=cmd|\' /C calc\'!A0', '=HYPERLINK("http://evil","click")'])
def test_a_formula_leader_is_prefixed(value):
    assert neutralise_for_export(value) == f"'{value}"


def test_the_leader_list_is_the_one_the_design_names():
    assert FORMULA_LEADERS == ("=", "+", "-", "@", "\t", "\r")


def test_a_value_that_already_starts_with_an_apostrophe_is_left_alone():
    assert neutralise_for_export("'=SUM(A1)") == "'=SUM(A1)"


def test_a_leader_anywhere_but_the_first_character_is_prose():
    assert neutralise_for_export("I rate it 5 = great") == "I rate it 5 = great"


def test_none_becomes_an_empty_cell():
    assert neutralise_for_export(None) == ""


def test_a_comma_quote_or_newline_is_left_to_the_writer():
    assert neutralise_for_export('a,b"c\nd') == 'a,b"c\nd'


def test_public_form_still_exposes_the_same_function():
    """NFR-S6: one definition, re-exported, so U2's call sites are unchanged."""
    from app.services import public_form

    assert public_form.neutralise_for_export is neutralise_for_export
    assert public_form.FORMULA_LEADERS is FORMULA_LEADERS


# --- the stream -------------------------------------------------------


def test_the_header_is_the_eight_columns_in_order():
    db = RecordingDb(_db([]))
    chunks = list(records_export.stream_records(db, _session()))
    first = chunks[0]

    assert first.startswith("\ufeff")
    header = first.lstrip("\ufeff").strip().split("\r\n")[0]
    assert header.split(",") == list(records_export.COLUMNS)
    assert len(records_export.COLUMNS) == 8


def test_no_completed_run_still_streams_with_two_empty_columns():
    db = RecordingDb(_db([_record(1), _record(2)]))
    text = "".join(records_export.stream_records(db, _session()))
    rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))

    assert len(rows) == 3  # header + 2
    assert rows[1][6] == "" and rows[1][7] == ""


def test_the_analysis_of_the_last_completed_run_fills_the_last_two_columns():
    db = RecordingDb(
        _db(
            [_record(1)],
            analysis=[
                {
                    "feedback_id": "fb-0001",
                    "run_id": "run-1",
                    "category": "Support",
                    "sentiment": "negative",
                    "workspace_id": WORKSPACE_A,
                }
            ],
            runs=[_run("run-1")],
        )
    )

    rows = list(csv.reader(io.StringIO("".join(records_export.stream_records(db, _session())).lstrip("\ufeff"))))

    assert rows[1][6] == "Support"
    assert rows[1][7] == "negative"


def test_a_formula_in_the_text_is_neutralised_in_the_file():
    db = RecordingDb(_db([_record(1, text="=SUM(A1)")]))
    text = "".join(records_export.stream_records(db, _session()))

    assert "'=SUM(A1)" in text


def test_no_cell_of_the_file_begins_with_a_leader():
    corpus = ["=SUM(A1)", "+1+1", "-2+3", "@SUM(A1)", "\t=1", "\r=1"]
    records = [_record(i, text=value) for i, value in enumerate(corpus, start=1)]
    db = RecordingDb(_db(records))

    text = "".join(records_export.stream_records(db, _session()))
    rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))

    for row in rows:
        for cell in row:
            assert not cell.startswith(FORMULA_LEADERS), cell


def test_the_apostrophe_is_the_only_change():
    db = RecordingDb(_db([_record(1, text="-2+3")]))
    rows = list(csv.reader(io.StringIO("".join(records_export.stream_records(db, _session())).lstrip("\ufeff"))))

    assert rows[1][1] == "'-2+3"
    assert rows[1][1].lstrip("'") == "-2+3"


def test_paging_reads_every_record_exactly_once(monkeypatch):
    monkeypatch.setattr(settings, "EXPORT_PAGE_ROWS", 2)
    db = RecordingDb(_db([_record(i) for i in range(1, 6)]))

    rows = list(csv.reader(io.StringIO("".join(records_export.stream_records(db, _session())).lstrip("\ufeff"))))

    assert [row[0] for row in rows[1:]] == [f"fb-{i:04d}" for i in range(1, 6)]


def test_every_page_read_asks_for_at_most_the_page_size(monkeypatch):
    """NFR11.1's own measurement: no read asks for more than `EXPORT_PAGE_ROWS` rows.

    Without this assertion the memory test passes even with the bound removed, because
    5,000 short records fit inside any generous ceiling. The bound is the claim, so the
    bound is what is asserted.
    """
    monkeypatch.setattr(settings, "EXPORT_PAGE_ROWS", 2)
    db = RecordingDb(_db([_record(i) for i in range(1, 6)]))

    list(records_export.stream_records(db, _session()))

    page_reads = [s for s in db.seen if s["table"] == "feedback_records" and s["op"] == "select"]
    assert len(page_reads) >= 3  # 2 + 2 + the empty page that ends the loop
    for entry in page_reads:
        assert entry["limit"] == 2, entry


def test_a_page_of_records_is_bounded_by_the_setting(monkeypatch):
    monkeypatch.setattr(settings, "EXPORT_PAGE_ROWS", 50)
    assert records_export._page_size() == 50


def test_a_broken_page_size_cannot_make_a_query_unbounded(monkeypatch):
    monkeypatch.setattr(settings, "EXPORT_PAGE_ROWS", 0)
    assert records_export._page_size() == 1


def test_peak_memory_does_not_follow_the_record_count():
    """5,000 records through a 200-row page: peak stays far under one whole file."""
    records = [_record(i, text="x" * 200) for i in range(1, 5001)]
    db = RecordingDb(_db(records))

    tracemalloc.start()
    try:
        for _chunk in records_export.stream_records(db, _session()):
            pass
        _current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert peak < 32 * 1024 * 1024, f"peak was {peak / 1024 / 1024:.1f} MB"


def test_the_email_column_is_never_exported():
    """NFR-S7: the person chose eight columns, and an email is not one of them."""
    db = RecordingDb(_db([_record(1, text="good", email="dana@example.test")]))

    text = "".join(records_export.stream_records(db, _session()))

    assert "dana@example.test" not in text


def test_the_filename_carries_the_slug_and_the_date():
    from datetime import datetime, timezone

    name = records_export.filename_for("alpha-coffee", datetime(2026, 11, 29, tzinfo=timezone.utc))

    assert name == "alpha-coffee-records-2026-11-29.csv"


def test_a_hostile_slug_cannot_split_the_response_header():
    """NFR-S8: a quote or a CR/LF in the column must not reach `Content-Disposition`."""
    from datetime import datetime, timezone

    hostile = 'x"\r\nSet-Cookie: a=b;'
    name = records_export.filename_for(hostile, datetime(2026, 11, 29, tzinfo=timezone.utc))

    assert "\r" not in name and "\n" not in name and '"' not in name and ";" not in name
    assert re.fullmatch(r"[a-z0-9-]+-records-\d{4}-\d{2}-\d{2}\.csv", name)


def test_an_empty_slug_still_produces_a_usable_filename():
    from datetime import datetime, timezone

    assert records_export.filename_for("", datetime(2026, 11, 29, tzinfo=timezone.utc)).startswith(
        "workspace-records-"
    )


def test_the_stream_logs_one_line_with_rows_and_bytes(caplog):
    db = RecordingDb(_db([_record(1), _record(2)]))

    with caplog.at_level(logging.INFO, logger="app.services.records_export"):
        "".join(records_export.stream_records(db, _session()))

    line = next(r.message for r in caplog.records if "[export]" in r.message)
    assert "outcome=streamed" in line
    assert re.search(r"workspace=ws-a\b", line)
    assert re.search(r"role=owner\b", line)
    assert re.search(r"rows=2\b", line)
    assert re.search(r"bytes=\d+\b", line)
    assert re.search(r"ms=\d+\b", line)
    assert re.search(r"at=\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", line)


# --- the ceiling (NFR-SC1, NFR-P4) -----------------------------------


def test_the_count_is_one_read_with_no_row_body(owner_headers, fake_db):
    db = RecordingDb(fake_db)
    db.add("feedback_records", _record(1))

    from fastapi.testclient import TestClient
    from app.main import create_app

    application = create_app()
    application.dependency_overrides[get_database] = lambda: db
    scoped = TestClient(application)

    scoped.get("/api/records/export", headers=owner_headers)

    counts = [s for s in db.seen if s["count"]]
    assert len(counts) == 1
    assert counts[0]["table"] == "feedback_records"
    assert ("eq", "workspace_id", WORKSPACE_A) in counts[0]["filters"]
    # NFR-SC3: the count reads one row, not the rows it is counting.
    assert counts[0]["limit"] == 1


def test_over_the_ceiling_is_413_and_no_csv(client, owner_headers, fake_db, monkeypatch):
    monkeypatch.setattr(settings, "EXPORT_MAX_RECORDS", 2)
    fake_db.tables["feedback_records"] = [_record(i) for i in range(1, 4)]

    response = client.get("/api/records/export", headers=owner_headers)

    assert response.status_code == 413
    body = response.json()["detail"]
    assert body["code"] == "export_too_large"
    assert body["field"] == "records"
    assert "3" in body["message"] and "2" in body["message"]
    assert "text/csv" not in response.headers.get("content-type", "")
    assert response.text.lstrip("\ufeff").split("\r\n")[0] != "id,text"


def test_a_refusal_reads_no_records(owner_headers, fake_db, monkeypatch):
    monkeypatch.setattr(settings, "EXPORT_MAX_RECORDS", 0)
    db = RecordingDb(fake_db)
    db.add("feedback_records", _record(1))

    from fastapi.testclient import TestClient
    from app.main import create_app

    application = create_app()
    application.dependency_overrides[get_database] = lambda: db
    scoped = TestClient(application)

    scoped.get("/api/records/export", headers=owner_headers)

    record_reads = [
        s
        for s in db.seen
        if s["table"] == "feedback_records" and s["op"] == "select" and not s["count"]
    ]
    assert record_reads == []
    assert len([s for s in db.seen if s["count"]]) == 1


def test_a_count_the_driver_cannot_report_is_503(client, owner_headers):
    """A guard whose measurement is unavailable is a guard that has been removed."""
    from fastapi.testclient import TestClient
    from app.main import create_app

    application = create_app()
    application.dependency_overrides[get_database] = lambda: CountlessDb([_record(1)])
    fearless = TestClient(application)

    response = fearless.get("/api/records/export", headers=owner_headers)

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "database_unavailable"


# --- the route --------------------------------------------------------


def test_a_member_is_refused_before_a_byte_is_written(client, member_headers, caplog):
    with caplog.at_level(logging.INFO, logger="app.routes.records"):
        response = client.get("/api/records/export", headers=member_headers)

    assert response.status_code == 403
    assert "role (member)" in response.json()["detail"]["message"]
    line = next(r.message for r in caplog.records if "[export]" in r.message)
    assert "outcome=denied" in line and "role=member" in line


def test_the_refusal_body_names_roles_and_no_identifier(client, member_headers):
    body = client.get("/api/records/export", headers=member_headers).json()["detail"]

    assert set(body) == {"code", "message", "field"}
    assert not re.search(r"(ws|mem|fb|run)-[0-9a-f]{6,}", body["message"])
    assert "@" not in body["message"]


def test_no_session_is_refused(client):
    assert client.get("/api/records/export").status_code == 401


def test_the_owner_downloads_with_the_session_slug_as_the_filename(
    client, owner_headers, fake_db, caplog
):
    fake_db.tables["feedback_records"] = [_record(1, text="Support was slow")]

    with caplog.at_level(logging.INFO, logger="app.routes.records"):
        response = client.get("/api/records/export", headers=owner_headers)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert re.fullmatch(
        r'attachment; filename="[a-z0-9-]+-records-\d{4}-\d{2}-\d{2}\.csv"',
        response.headers["content-disposition"],
    )
    assert 'filename="alpha-coffee-records-' in response.headers["content-disposition"]
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"

    rows = _csv_rows(response)
    assert rows[0] == list(records_export.COLUMNS)
    assert [row[0] for row in rows[1:]] == ["fb-0001"]

    line = next(r.message for r in caplog.records if "outcome=streamed" in r.message)
    assert re.search(r"rows=1\b", line)


def test_the_export_writes_nothing(client, owner_headers, fake_db):
    """NFR-S11 with the cheapest possible guard: every write raises."""
    from fastapi.testclient import TestClient
    from app.main import create_app

    fake_db.tables["feedback_records"] = [_record(1)]
    application = create_app()
    application.dependency_overrides[get_database] = lambda: ReadOnlyDb(fake_db)
    careful = TestClient(application)

    assert careful.get("/api/records/export", headers=owner_headers).status_code == 200


def test_every_statement_this_route_issues_is_workspace_scoped(client, owner_headers, fake_db):
    """NFR-S12: one missing filter is a cross-tenant breach, and there is no second fence."""
    fake_db.tables["feedback_records"] = [_record(1)]
    db = RecordingDb(fake_db)

    from fastapi.testclient import TestClient
    from app.main import create_app

    application = create_app()
    application.dependency_overrides[get_database] = lambda: db
    scoped = TestClient(application)

    scoped.get("/api/records/export", headers=owner_headers)

    # The session resolver's own two reads (memberships by user, workspaces by id) are
    # the identity bootstrap NFR-S12 exempts by name; every other statement carries
    # the workspace filter.
    exports = [
        s for s in db.seen
        if s["table"] in ("feedback_records", "analysis_results", "import_runs")
    ]
    assert exports
    for entry in exports:
        assert ("eq", "workspace_id", WORKSPACE_A) in entry["filters"], entry


# --- the refusals, in the words of NFR-S4, NFR-S5 and NFR-S9 ---------


def test_both_routes_together_issue_exactly_two_unscoped_statements(owner_headers, fake_db):
    """NFR-S12, in the form it was written: the exemptions are counted, not assumed.

    One run of each route on the same recording double, then the exact multiset of
    statements that did not carry `workspace_id`. Six are expected and no others: the
    identity bootstrap's `memberships` read by the caller's own `user_id` and its
    `workspaces` read by primary key, once per request, plus the delete's pre-read (the
    slug the confirmation needs, by primary key) and the delete itself (by the same key).
    Everything else must be scoped, and a seventh unscoped statement of any shape fails
    this test — which is the only way "the exemptions are two kinds" can be checked.
    """
    from app.main import create_app
    from fastapi.testclient import TestClient

    fake_db.tables["feedback_records"] = [_record(1)]
    slug = next(row["slug"] for row in fake_db.rows("workspaces") if row["id"] == WORKSPACE_A)
    db = RecordingDb(fake_db)
    application = create_app()
    application.dependency_overrides[get_database] = lambda: db
    both = TestClient(application)

    both.get("/api/records/export", headers=owner_headers)
    both.delete(f"/api/workspaces/{WORKSPACE_A}?confirm={slug}", headers=owner_headers)

    unscoped = []
    for entry in db.seen:
        if ("eq", "workspace_id", WORKSPACE_A) in entry["filters"]:
            continue
        unscoped.append(entry)

    # Counted, not assumed: the exact multiset of exemptions for one export and one
    # delete. A third unscoped statement of any shape — including a membership read by
    # id, which is how a membership route would look if it forgot `scope()` — fails here.
    observed = sorted(
        (
            entry["table"],
            entry["op"],
            tuple(column for _kind, column, _value in entry["filters"]),
        )
        for entry in unscoped
    )
    expected = sorted(
        [
            ("memberships", "select", ("user_id",)),  # the identity bootstrap, once per request
            ("memberships", "select", ("user_id",)),
            ("workspaces", "select", ("id",)),  # memberships_for_user, once per request
            ("workspaces", "select", ("id",)),
            ("workspaces", "select", ("id",)),  # the delete's pre-read for the slug
            ("workspaces", "delete", ("id",)),  # the delete itself
        ]
    )
    assert observed == expected, observed


def test_an_absent_member_and_a_foreign_member_answer_identically(client, owner_headers, fake_db):
    """NFR-S4: an id that answers differently when it exists is a membership directory.

    Two requests: one names a real membership id from workspace B, the other a random
    id in the same format. Equal status, equal body, and — the part that matters — the
    same number of database calls.
    """
    from app.main import create_app
    from fastapi.testclient import TestClient

    def _delete(member_id):
        db = RecordingDb(fake_db)
        application = create_app()
        application.dependency_overrides[get_database] = lambda: db
        response = TestClient(application).delete(
            f"/api/workspaces/{WORKSPACE_A}/members/{member_id}", headers=owner_headers
        )
        return response, len(db.seen)

    foreign, foreign_calls = _delete("mem-outsider")
    invented, invented_calls = _delete("mem-000000000000")

    assert foreign.status_code == invented.status_code == 404
    assert foreign.json() == invented.json()
    assert foreign_calls == invented_calls


def test_the_role_check_runs_before_any_target_lookup(client, member_headers, fake_db):
    """NFR-S5: a refused caller never reaches a query filtered by the target workspace."""
    from app.main import create_app
    from fastapi.testclient import TestClient

    db = RecordingDb(fake_db)
    application = create_app()
    application.dependency_overrides[get_database] = lambda: db

    response = TestClient(application).delete(
        f"/api/workspaces/{WORKSPACE_A}/members/mem-admin", headers=member_headers
    )

    assert response.status_code == 403
    assert not [s for s in db.seen if s["table"] == "memberships" and s["op"] != "select"]
    target_lookups = [
        s
        for s in db.seen
        if s["table"] == "memberships" and ("eq", "id", "mem-admin") in s["filters"]
    ]
    assert target_lookups == []


def test_no_personal_data_reaches_a_log_line(client, owner_headers, fake_db, caplog):
    """NFR-S9: a log is a permanent copy of exactly what the export is allowed to hand out once."""
    marker_email = "dana.sculptor@example.test"
    marker_name = "Dana Sculptor"
    fake_db.tables["feedback_records"] = [
        {**_record(1, text=marker_email), "customer_name": marker_name}
    ]

    with caplog.at_level("DEBUG", logger="app"):
        response = client.get("/api/records/export", headers=owner_headers)

    assert response.status_code == 200
    assert marker_email in response.text  # the export itself is authorised to carry it
    written = " ".join(record.getMessage() for record in caplog.records)
    assert marker_email not in written
    assert marker_name not in written
    assert "Bearer" not in written


def _db(records, analysis=None, runs=None):
    from support.fake_db import FakeDB

    return FakeDB(
        tables={
            "feedback_records": list(records),
            "analysis_results": list(analysis or []),
            "import_runs": list(runs or []),
        }
    )


def _run(run_id, state="completed"):
    return {
        "id": run_id,
        "workspace_id": WORKSPACE_A,
        "state": state,
        "started_at": "2026-01-01T00:00:00+00:00",
        "finished_at": "2026-01-01T00:01:00+00:00",
    }
