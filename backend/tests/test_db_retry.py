"""The database client's retry wrapper (NFR2.1).

A reset mid-response from PostgREST is a network event, not a data error, and
without this wrapper it marked a whole run failed four seconds in.
"""

import httpx
import pytest

from app.core import db_retry


class FlakyQuery:
    """A builder that raises the same error ``times`` times before answering."""

    def __init__(self, times: int, error: Exception) -> None:
        self.remaining = times
        self.error = error
        self.calls = 0

    def select(self, *_args):
        return self

    def eq(self, *_args):
        return self

    def execute(self):
        self.calls += 1
        if self.remaining > 0:
            self.remaining -= 1
            raise self.error
        return "rows"


class FlakyClient:
    def __init__(self, query) -> None:
        self.query = query

    def table(self, _name):
        return self.query


def test_a_dropped_connection_is_retried_and_the_call_still_answers(monkeypatch):
    monkeypatch.setattr(db_retry.time, "sleep", lambda _seconds: None)

    query = FlakyQuery(times=1, error=httpx.RemoteProtocolError("server disconnected"))
    client = db_retry.RetryingClient(FlakyClient(query))

    result = client.table("feedback_records").select("id").eq("workspace_id", "ws-1").execute()

    assert result == "rows"
    assert query.calls == 2


def test_a_permanent_connection_failure_is_raised_after_the_last_attempt(monkeypatch):
    monkeypatch.setattr(db_retry.time, "sleep", lambda _seconds: None)

    query = FlakyQuery(times=99, error=httpx.ConnectError("no route"))
    client = db_retry.RetryingClient(FlakyClient(query))

    with pytest.raises(httpx.ConnectError):
        client.table("feedback_records").select("id").execute()

    assert query.calls == db_retry.ATTEMPTS


def test_a_data_error_is_not_retried(monkeypatch):
    monkeypatch.setattr(db_retry.time, "sleep", lambda _seconds: None)

    query = FlakyQuery(times=99, error=ValueError("that column does not exist"))
    client = db_retry.RetryingClient(FlakyClient(query))

    with pytest.raises(ValueError):
        client.table("feedback_records").select("id").execute()

    assert query.calls == 1, "a bug in the query is not a network event"


def test_the_auth_helper_is_passed_through_untouched():
    class WithAuth:
        auth = "the real auth client"

        def table(self, _name):
            return FlakyQuery(times=0, error=ValueError())

    client = db_retry.RetryingClient(WithAuth())

    assert client.auth == "the real auth client"
