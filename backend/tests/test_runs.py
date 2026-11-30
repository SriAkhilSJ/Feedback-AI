"""Runs: 202, one at a time, stall clearing, terminal states, per-file results."""

import logging
from datetime import datetime, timedelta, timezone

import pytest

from app.config import settings
from app.services import runs as runs_service
from app.services.analysis import get_provider_factory
from conftest import GOOD_CSV, WORKSPACE_A, uploads_payload


def _iso(minutes_ago: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)).isoformat()


def _start(client, headers, folder, names):
    return client.post("/api/feedback/run", headers=headers, files=uploads_payload(folder, names))


def _active_run(db):
    active = [
        row for row in db.rows("import_runs") if row.get("state") in runs_service.ACTIVE_STATES
    ]
    return active[-1] if active else None


class SlowRecordProvider:
    """A provider whose every record spends longer than the stall window.

    A record that takes the 60 s read timeout plus a retry is exactly the case
    that used to look like a dead run: the batch heartbeat only moved at the end
    of twenty records. This provider ages the stored heartbeat on every call and
    polls the run while the next record is in flight, so the test fails if the
    heartbeat is not refreshed per record.
    """

    name = "slow"

    def __init__(self, db, session, stall_minutes: int = 20) -> None:
        self.db = db
        self.session = session
        self.stall_minutes = stall_minutes
        self.heartbeats = []
        self.states_seen_mid_batch = []

    def classify(self, text):
        run = _active_run(self.db)
        self.heartbeats.append(run.get("heartbeat_at"))
        if len(self.heartbeats) > 1:
            # A poll arrives while this record is still being classified.
            self.states_seen_mid_batch.append(
                runs_service.read_run(self.db, self.session, run["id"])["state"]
            )
        # This record just took longer than the whole stall window.
        run["heartbeat_at"] = _iso(self.stall_minutes)
        return {"score": -0.8, "category": "Support", "key_phrase": "slow"}


class TerminalPollProvider:
    """Marks the run failed mid-flight, the way a poll clearing a stall would."""

    name = "terminal-poll"

    def __init__(self, db) -> None:
        self.db = db
        self.calls = 0

    def classify(self, text):
        self.calls += 1
        if self.calls == 2:
            run = _active_run(self.db)
            run["state"] = "failed"
            run["error_cause"] = runs_service.STALL_CAUSE
            run["finished_at"] = _iso(0)
        return {"score": -0.8, "category": "Support", "key_phrase": "slow"}


class CrashingProvider:
    """Fails with an exception whose own text carries an identifier."""

    name = "crash"

    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True

    def classify(self, text):
        raise RuntimeError("the row for ada@example.com broke the analyser")


def test_a_run_is_accepted_with_202_and_a_run_id(client, owner_headers, csv_folder, run_queue):
    response = _start(client, owner_headers, csv_folder, ["good.csv"])

    assert response.status_code == 202
    assert response.json()["state"] == "queued"
    assert response.json()["runId"].startswith("run-")
    assert len(run_queue.jobs) == 1


def test_a_completed_run_reports_counts_and_per_file_results(client, owner_headers, csv_folder, run_queue):
    run_id = _start(client, owner_headers, csv_folder, ["good.csv"]).json()["runId"]
    run_queue.run_all()

    body = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()

    assert body["state"] == "completed"
    assert body["counts"]["filesRead"] == 1
    assert body["counts"]["rowsImported"] == 6
    assert body["files"][0]["name"] == "good.csv"
    assert body["files"][0]["outcome"] == "ok"
    assert body["error"] is None


def test_a_finished_run_reports_the_work_it_did_not_only_where_it_ended(
    client, owner_headers, csv_folder, run_queue
):
    """The counters a progress bar needs, so the panel can say "6 of 6"."""
    run_id = _start(client, owner_headers, csv_folder, ["good.csv"]).json()["runId"]
    run_queue.run_all()

    counts = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()["counts"]

    assert counts["filesTotal"] == 1
    assert counts["rowsTotal"] == 6
    assert counts["rowsAnalysed"] == 6


def test_a_non_csv_in_the_folder_does_not_leave_the_file_bar_short(
    client, owner_headers, run_queue
):
    """A README beside the CSVs is ignored, so it must not count toward the total."""
    folder = {
        "good.csv": b'text,date\n"Slow support",2024-11-01\n"Fast delivery",2024-11-02\n',
        "README.txt": b"notes",
    }

    run_id = _start(client, owner_headers, folder, ["good.csv", "README.txt"]).json()["runId"]
    run_queue.run_all()

    counts = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()["counts"]

    assert counts["filesTotal"] == 1
    assert counts["filesRead"] == 1


def test_the_progress_stream_pushes_the_run_and_ends_on_a_terminal_state(
    client, owner_headers, csv_folder, run_queue
):
    run_id = _start(client, owner_headers, csv_folder, ["good.csv"]).json()["runId"]
    run_queue.run_all()

    response = client.get(f"/api/feedback/runs/{run_id}/stream", headers=owner_headers)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: progress" in response.text
    assert '"state": "completed"' in response.text
    assert '"rowsAnalysed": 6' in response.text


def test_the_progress_stream_requires_a_session(client):
    assert client.get("/api/feedback/runs/run-1/stream").status_code == 401


def test_the_stream_pushes_each_change_instead_of_one_snapshot(
    client, owner_headers, fake_db
):
    """The stream is live: a change made while it is open arrives as its own frame."""
    import threading
    import time as clock

    fake_db.rows("import_runs").append(
        {
            "id": "run-live",
            "workspace_id": WORKSPACE_A,
            "state": "analysing",
            "started_at": _iso(1),
            "heartbeat_at": _iso(0),
            "finished_at": None,
            "files_read": 1,
            "files_total": 1,
            "rows_total": 3,
            "rows_analysed": 1,
            "rows_imported": 3,
            "rows_skipped": 0,
            "duplicates_skipped": 0,
            "error_cause": None,
        }
    )

    def finish_it() -> None:
        clock.sleep(0.6)
        row = next(item for item in fake_db.rows("import_runs") if item["id"] == "run-live")
        row.update({"state": "completed", "rows_analysed": 3, "finished_at": _iso(0)})

    worker = threading.Thread(target=finish_it, daemon=True)
    worker.start()

    body = client.get("/api/feedback/runs/run-live/stream", headers=owner_headers).text
    worker.join(timeout=5)

    frames = body.count("event: progress")
    assert frames >= 2, "a change during the stream must arrive as a new frame"
    assert '"rowsAnalysed": 1' in body
    assert '"rowsAnalysed": 3' in body
    assert '"state": "completed"' in body


def test_a_second_press_while_a_run_is_live_is_refused_with_409(
    client, owner_headers, csv_folder, run_queue
):
    _start(client, owner_headers, csv_folder, ["good.csv"])

    second = _start(client, owner_headers, csv_folder, ["good.csv"])

    assert second.status_code == 409
    assert second.json()["detail"]["code"] == "conflict"


def test_a_live_worker_blocks_a_second_press_after_its_row_was_marked_failed(
    client, owner_headers, csv_folder, fake_db, run_queue
):
    """A stalled row is not enough: the thread that owns it still holds the workspace."""
    started = _start(client, owner_headers, csv_folder, ["good.csv"]).json()["runId"]
    row = next(item for item in fake_db.rows("import_runs") if item["id"] == started)
    # What a poll clearing a stall writes while the worker keeps working.
    row["state"] = "failed"
    row["error_cause"] = runs_service.STALL_CAUSE

    second = _start(client, owner_headers, csv_folder, ["good.csv"])

    assert second.status_code == 409
    assert second.json()["detail"]["code"] == "conflict"
    assert len(run_queue.jobs) == 1, "no second worker was scheduled"


def test_a_member_may_not_run_analysis(client, member_headers, csv_folder):
    response = _start(client, member_headers, csv_folder, ["good.csv"])

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "forbidden"


def test_an_empty_folder_and_a_folder_without_csv_say_different_things(
    client, owner_headers, csv_folder
):
    empty = client.post("/api/feedback/run", headers=owner_headers)
    no_csv = _start(client, owner_headers, {"notes.txt": b"hello"}, ["notes.txt"])

    assert empty.status_code == 422
    assert no_csv.status_code == 422
    assert empty.json()["detail"]["message"] != no_csv.json()["detail"]["message"]
    assert empty.json()["detail"]["field"] == "files"


def test_a_folder_of_unreadable_csvs_is_refused_and_starts_no_run(
    client, owner_headers, fake_db, run_queue
):
    """BR1.6: the extension alone does not make a folder ready."""
    response = _start(
        client,
        owner_headers,
        {
            "corrupt.csv": b"\xff\xfe\x00\x81binary",
            "no-text-column.csv": b"id,score\n1,5\n",
        },
        ["corrupt.csv", "no-text-column.csv"],
    )

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "files"
    assert "none of them can be read" in response.json()["detail"]["message"]
    assert fake_db.rows("import_runs") == []
    assert run_queue.jobs == []


def test_an_unreadable_file_is_named_and_the_run_continues(
    client, owner_headers, csv_folder, run_queue
):
    run_id = _start(client, owner_headers, csv_folder, ["corrupt.csv", "good.csv"]).json()["runId"]
    run_queue.run_all()

    body = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()
    by_name = {row["name"]: row for row in body["files"]}

    assert body["state"] == "completed"
    assert by_name["corrupt.csv"]["outcome"] == "unreadable"
    assert by_name["corrupt.csv"]["reason"]
    assert by_name["good.csv"]["outcome"] == "ok"
    assert body["counts"]["filesRead"] == 1


def test_a_partial_file_is_reported_as_partial(client, owner_headers, csv_folder, run_queue):
    run_id = _start(client, owner_headers, csv_folder, ["malformed.csv"]).json()["runId"]
    run_queue.run_all()

    body = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()

    assert body["files"][0]["outcome"] == "partial"
    assert body["counts"]["rowsSkipped"] == 2


def test_a_rerun_imports_nothing_and_is_still_completed(
    client, owner_headers, csv_folder, run_queue, stub_provider
):
    _start(client, owner_headers, csv_folder, ["good.csv"])
    run_queue.run_all()
    calls_after_first_run = len(stub_provider.calls)

    run_id = _start(client, owner_headers, csv_folder, ["good.csv"]).json()["runId"]
    run_queue.run_all()

    body = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()

    assert body["state"] == "completed"
    assert body["counts"]["rowsImported"] == 0
    assert body["counts"]["duplicatesSkipped"] == 6
    # The same records were classified by the first run, so paying the model
    # again for identical text would be waste.
    assert len(stub_provider.calls) == calls_after_first_run


def test_a_previous_result_written_under_another_analysis_version_is_not_reused(
    client, owner_headers, csv_folder, fake_db, run_queue, stub_provider
):
    """A prompt change changes what an answer means, so old answers are re-asked.

    The first version of the reuse path had no version key, so it would have
    pinned every already-analysed record to the answer the new prompt exists to
    replace, and reported the run as completed over an unchanged dashboard.
    """
    _start(client, owner_headers, csv_folder, ["good.csv"])
    run_queue.run_all()
    calls_after_first_run = len(stub_provider.calls)

    for row in fake_db.rows("analysis_results"):
        row["analysis_version"] = 0  # produced before the column existed

    _start(client, owner_headers, csv_folder, ["good.csv"])
    run_queue.run_all()

    assert len(stub_provider.calls) == calls_after_first_run + 6


def test_a_record_with_no_text_is_never_sent_to_the_model(
    client, owner_headers, csv_folder, fake_db, run_queue, stub_provider
):
    """The legacy table's text column is nullable, so a blank record can exist."""
    fake_db.rows("feedback_records").append(
        {
            "id": "fb-blank",
            "workspace_id": WORKSPACE_A,
            "text": None,
            "submitted_at": _iso(0),
            "rating": None,
            "customer_name": None,
            "source": "legacy",
            "source_file": "legacy.csv",
            "source_row": 2,
            "dedupe_key": "legacy-blank",
            "date_was_missing": False,
        }
    )

    run_id = _start(client, owner_headers, csv_folder, ["good.csv"]).json()["runId"]
    run_queue.run_all()

    body = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()

    assert "" not in stub_provider.calls
    assert all(call.strip() for call in stub_provider.calls)
    assert body["state"] == "completed"


def test_a_start_that_cannot_be_scheduled_does_not_lock_the_workspace(
    app, client, owner_headers, csv_folder, fake_db
):
    """A queued row nobody will run would refuse every press for the stall window."""

    def refuse_to_schedule(_work) -> None:
        raise RuntimeError("no thread available")

    app.dependency_overrides[runs_service.get_run_scheduler] = lambda: refuse_to_schedule

    with pytest.raises(RuntimeError):
        _start(client, owner_headers, csv_folder, ["good.csv"])

    queued = [row for row in fake_db.rows("import_runs") if row["state"] == "queued"]
    assert queued == [], "a run that was never scheduled must not stay queued"
    assert fake_db.rows("import_runs")[-1]["state"] == "failed"


def test_one_unpublishable_record_does_not_fail_the_whole_run(
    client, owner_headers, fake_db, run_queue
):
    """D1: a record the analysis guard refuses is skipped, not fatal.

    Masking is a single pass, so "@bob@mastodon" masks to "[handle]@mastodon" and
    build_payload refuses to send it. Before this, one such record failed every
    run in the workspace, forever, and the product has no delete path.
    """
    folder = {
        "mixed.csv": (
            b'text,date\n'
            b'"@bob@mastodon wrote this",2024-11-01\n'
            b'"Slow support again",2024-11-02\n'
            b'"Fast delivery today",2024-11-03\n'
        )
    }

    run_id = _start(client, owner_headers, folder, ["mixed.csv"]).json()["runId"]
    run_queue.run_all()

    body = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()

    assert body["state"] == "completed"
    assert body["counts"]["rowsAnalysed"] == 2, "the two usable records were still analysed"


def test_a_run_of_only_unpublishable_records_fails_by_name_instead_of_going_blank(
    client, owner_headers, run_queue
):
    """Skipping everything must not leave a completed run with no results."""
    folder = {"poison.csv": b'text,date\n"@bob@mastodon",2024-11-01\n'}

    run_id = _start(client, owner_headers, folder, ["poison.csv"]).json()["runId"]
    run_queue.run_all()

    body = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()

    assert body["state"] == "failed"
    assert "refused" in (body["error"] or "").lower()


def test_a_rerun_of_the_same_folder_still_fills_the_dashboard(
    client, owner_headers, csv_folder, run_queue
):
    """The defect a person hits by pressing Run analysis twice.

    The second run imports nothing because every row is a duplicate, so it must
    reuse the stored results. Returning early instead pinned the dashboard to a
    completed run with no results, and the person's whole dashboard went blank.
    """
    _start(client, owner_headers, csv_folder, ["good.csv"])
    run_queue.run_all()

    run_id = _start(client, owner_headers, csv_folder, ["good.csv"]).json()["runId"]
    run_queue.run_all()

    dashboard = client.get("/api/dashboard", headers=owner_headers).json()

    assert dashboard["runId"] == run_id
    assert dashboard["empty"] is False
    assert dashboard["metrics"]["records"] == 6
    assert dashboard["complained"] or dashboard["loved"]
    assert dashboard["recommendations"]


def test_identical_text_without_a_date_is_imported_twice(
    client, owner_headers, csv_folder, run_queue
):
    run_id = _start(client, owner_headers, csv_folder, ["dateless.csv"]).json()["runId"]
    run_queue.run_all()

    body = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()

    assert body["counts"]["rowsImported"] == 2
    assert body["counts"]["duplicatesSkipped"] == 0


def test_a_run_with_no_usable_rows_ends_completed_no_usable_records(
    client, owner_headers, run_queue
):
    response = _start(
        client,
        owner_headers,
        {"empty-text.csv": b'text,date\n"",2024-01-01\n"   ",2024-01-02\n'},
        ["empty-text.csv"],
    )
    run_id = response.json()["runId"]
    run_queue.run_all()

    body = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()

    assert body["state"] == "completed_no_usable_records"


def test_a_provider_failure_is_surfaced_as_the_run_cause(
    client, owner_headers, csv_folder, run_queue, stub_provider, fake_db
):
    stub_provider.fail_times = 1
    run_id = _start(client, owner_headers, csv_folder, ["good.csv"]).json()["runId"]
    run_queue.run_all()

    body = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()

    assert body["state"] == "failed"
    assert body["error"] == runs_service.PROVIDER_CAUSE
    assert fake_db.rows("analysis_results") == []


def test_a_slow_batch_keeps_heartbeating_and_is_never_marked_stalled(
    app, client, owner_headers, fake_db, owner_session, run_queue
):
    """One record may outlast the whole stall window; the run must survive it."""
    slow = SlowRecordProvider(fake_db, owner_session)
    app.dependency_overrides[get_provider_factory] = lambda: (lambda: slow)

    run_id = _start(client, owner_headers, {"slow.csv": GOOD_CSV.encode("utf-8")}, ["slow.csv"]).json()["runId"]
    run_queue.run_all()

    body = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()

    assert body["state"] == "completed"
    # Every record after the first began with a heartbeat the previous record's
    # completion had just refreshed, so the mid-batch polls saw a live run.
    assert slow.states_seen_mid_batch == ["analysing"] * (len(slow.heartbeats) - 1)
    fresh_after = datetime.now(timezone.utc) - timedelta(minutes=1)
    for heartbeat in slow.heartbeats[1:]:
        assert runs_service.parse_iso(heartbeat) > fresh_after


def test_a_poll_that_marks_a_live_run_failed_is_never_overwritten(
    app, client, owner_headers, fake_db, run_queue
):
    """The thread must not write 'completed' over the verdict a poll already made."""
    provider = TerminalPollProvider(fake_db)
    app.dependency_overrides[get_provider_factory] = lambda: (lambda: provider)

    run_id = _start(client, owner_headers, {"busy.csv": GOOD_CSV.encode("utf-8")}, ["busy.csv"]).json()["runId"]
    run_queue.run_all()

    row = next(item for item in fake_db.rows("import_runs") if item["id"] == run_id)

    assert row["state"] == "failed"
    assert row["error_cause"] == runs_service.STALL_CAUSE
    assert provider.calls >= 2


def test_the_provider_client_is_closed_when_the_run_finishes(
    client, owner_headers, csv_folder, run_queue, stub_provider
):
    _start(client, owner_headers, csv_folder, ["good.csv"])
    run_queue.run_all()

    assert stub_provider.closed is True


def test_the_provider_client_is_closed_when_the_run_fails(
    app, client, owner_headers, fake_db, run_queue
):
    crashing = CrashingProvider()
    app.dependency_overrides[get_provider_factory] = lambda: (lambda: crashing)

    _start(client, owner_headers, {"bad.csv": GOOD_CSV.encode("utf-8")}, ["bad.csv"])
    run_queue.run_all()

    assert crashing.closed is True


def test_an_aggregate_upload_over_the_limit_is_refused(
    client, owner_headers, fake_db, run_queue, monkeypatch
):
    monkeypatch.setattr(settings, "MAX_TOTAL_UPLOAD_SIZE_MB", 1)
    # Two valid CSVs of ~0.6 MB each: under the per-file ceiling, over the total.
    chunk = b"text\n" + b'"the coffee was good and the room was quiet"\n' * 12_000
    folder = {"one.csv": chunk, "two.csv": chunk}

    response = _start(client, owner_headers, folder, ["one.csv", "two.csv"])

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "files"
    assert "one run may read at most 1 MB" in response.json()["detail"]["message"]
    assert fake_db.rows("import_runs") == []
    assert run_queue.jobs == []


def test_a_crash_cause_is_logged_with_the_identifier_redacted(
    app, client, owner_headers, fake_db, run_queue, caplog
):
    crashing = CrashingProvider()
    app.dependency_overrides[get_provider_factory] = lambda: (lambda: crashing)

    with caplog.at_level(logging.ERROR):
        run_id = _start(
            client, owner_headers, {"bad.csv": GOOD_CSV.encode("utf-8")}, ["bad.csv"]
        ).json()["runId"]
        run_queue.run_all()

    row = next(item for item in fake_db.rows("import_runs") if item["id"] == run_id)
    assert row["state"] == "failed"
    assert "ada@example.com" not in caplog.text
    assert "[redacted]" in caplog.text


def test_two_polarities_of_one_title_persist_as_two_rows(
    client, owner_headers, fake_db, run_queue, stub_provider
):
    """A loved and a complained theme with one title are two themes, not one."""
    stub_provider.overrides["Alpha thing"] = {"score": 0.8, "category": "Support", "key_phrase": "slow"}
    stub_provider.overrides["Beta thing"] = {"score": -0.8, "category": "Support", "key_phrase": "slow"}
    folder = {"same-title.csv": b'text,date\n"Alpha thing",2024-11-01\n"Beta thing",2024-11-02\n'}

    run_id = _start(client, owner_headers, folder, ["same-title.csv"]).json()["runId"]
    run_queue.run_all()

    body = client.get(f"/api/feedback/runs/{run_id}", headers=owner_headers).json()
    themes = fake_db.rows("themes")

    assert body["state"] == "completed"
    assert len(themes) == 2
    assert {row["polarity"] for row in themes} == {"loved", "complained"}
    assert {row["title"] for row in themes} == {"Slow"}
    assert len({row["id"] for row in themes}) == 2


def test_a_poll_clears_a_stalled_run(client, owner_headers, fake_db):
    fake_db.rows("import_runs").append(
        {
            "id": "run-stalled",
            "workspace_id": WORKSPACE_A,
            "state": "analysing",
            "started_at": _iso(40),
            "heartbeat_at": _iso(20),
            "finished_at": None,
            "files_read": 1,
            "rows_imported": 2,
            "rows_skipped": 0,
            "duplicates_skipped": 0,
            "error_cause": None,
        }
    )

    body = client.get("/api/feedback/runs/run-stalled", headers=owner_headers).json()

    assert body["state"] == "failed"
    assert body["error"] == runs_service.STALL_CAUSE


def test_a_stalled_run_does_not_block_the_next_press(
    client, owner_headers, csv_folder, fake_db, run_queue
):
    fake_db.rows("import_runs").append(
        {
            "id": "run-dead",
            "workspace_id": WORKSPACE_A,
            "state": "reading",
            "started_at": _iso(50),
            "heartbeat_at": _iso(16),
            "finished_at": None,
            "files_read": 0,
            "rows_imported": 0,
            "rows_skipped": 0,
            "duplicates_skipped": 0,
            "error_cause": None,
        }
    )

    response = _start(client, owner_headers, csv_folder, ["good.csv"])

    assert response.status_code == 202
    dead = next(row for row in fake_db.rows("import_runs") if row["id"] == "run-dead")
    assert dead["state"] == "failed"
    assert dead["error_cause"] == runs_service.STALL_CAUSE


def test_an_unknown_run_is_not_found(client, owner_headers):
    response = client.get("/api/feedback/runs/run-nope", headers=owner_headers)

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "not_found"


def test_the_payload_that_reached_the_provider_was_masked(
    client, owner_headers, csv_folder, run_queue, stub_provider
):
    _start(client, owner_headers, csv_folder, ["good.csv"])
    run_queue.run_all()

    # The customer name column held "Ada Lovelace" and "Grace Hopper"; neither
    # may appear anywhere in what the provider received.
    joined = " ".join(stub_provider.calls)
    assert "Ada Lovelace" not in joined
    assert "Grace Hopper" not in joined
    assert "Alan Turing" not in joined
    assert len(stub_provider.calls) == 6
