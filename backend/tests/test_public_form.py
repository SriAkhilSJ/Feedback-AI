"""The public form: caller key, validation, the door, the ceiling, the route."""

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import get_database
from app.main import create_app
from app.services import public_form

SLUG = "crusor-ai-0123456789abcdef"
WEAK = "crusor-ai-abc123"


class _Result:
    def __init__(self, data):
        self.data = data


class _Query:
    def __init__(self, rows, slug=None):
        self._rows = rows
        self._slug = slug
        self._requested = None

    def select(self, *_a, **_k):
        return self

    def eq(self, column=None, value=None, **_k):
        if column == "slug":
            self._requested = value
        return self

    def limit(self, *_a, **_k):
        return self

    def execute(self):
        if self._requested is not None and self._requested != self._slug:
            return _Result([])
        return _Result(list(self._rows))


class _Rpc:
    def __init__(self, row):
        self._row = row

    def execute(self):
        return _Result([self._row] if self._row else [])


class StubDb:
    """Answers the slug lookup and the two functions, and records the calls.

    The slug lookup honours the door's real conditions — a workspace row only for
    the exact slug, and only when its flag is true — so a test that loses a
    condition fails instead of passing on a double that always agrees.
    """

    def __init__(self, open_door=True, gate=None, admit=None, slug=SLUG, flag=True):
        self.open_door = open_door
        self.gate = gate or {"decision": "ok", "wait_seconds": 0}
        self.admit = admit or {"decision": "stored", "wait_seconds": 0}
        self.slug = slug
        self.flag = flag
        self.rpc_calls = []

    def table(self, name):
        rows = []
        if name == "workspaces" and self.open_door:
            rows = [{"id": "ws-a", "settings": {"allow_public_submissions": self.flag}}]
        return _Query(rows, self.slug)

    def rpc(self, name, params):
        self.rpc_calls.append((name, params))
        return _Rpc(self.gate if name == "public_request_gate" else self.admit)


def _client(db):
    application = create_app()
    application.dependency_overrides[get_database] = lambda: db
    return TestClient(application)


def _post(client, slug=SLUG, **body):
    return client.post(
        f"/api/public/{slug}/feedback",
        json=body or {"message": "Support was slow"},
        headers={"accept": "application/json"},
    )


# --- the caller key ---------------------------------------------------


def test_two_addresses_in_one_ipv6_slash_64_share_a_key():
    a = public_form.caller_hash_for("2001:db8:85a3::8a2e:370:7334", "s")
    b = public_form.caller_hash_for("2001:db8:85a3::1", "s")
    assert a == b


def test_two_ipv6_networks_get_different_keys():
    a = public_form.caller_hash_for("2001:db8:85a3::1", "s")
    b = public_form.caller_hash_for("2001:db8:85a4::1", "s")
    assert a != b


def test_a_mapped_ipv4_peer_uses_the_ipv4_key():
    assert public_form.caller_hash_for("::ffff:203.0.113.5", "s") == public_form.caller_hash_for(
        "203.0.113.5", "s"
    )


def test_the_key_is_a_hash_and_never_the_address():
    key = public_form.caller_hash_for("203.0.113.5", "s")
    assert "203.0.113.5" not in key and len(key) == 64


def test_the_forwarded_hop_is_the_public_one_not_the_forged_first():
    class Req:
        headers = {"x-forwarded-for": "1.1.1.1, 8.8.8.8"}
        client = type("C", (), {"host": "10.0.0.1"})()

    assert public_form.caller_address(Req(), settings) == "8.8.8.8"


def test_the_platform_hop_is_skipped_so_the_bucket_does_not_rotate():
    """Regression: Render appends a private hop that changes per request.

    Keying on the last entry gave two requests 0.4 s apart two different caller
    hashes, so the 5/hour cap and the repeat check never fired.
    """
    class Req:
        headers = {"x-forwarded-for": "1.1.1.1, 8.8.8.8, 10.0.0.5"}
        client = type("C", (), {"host": "10.0.0.5"})()

    assert public_form.caller_address(Req(), settings) == "8.8.8.8"


def test_an_unparseable_hop_does_not_hide_the_callers_address():
    class Req:
        headers = {"x-forwarded-for": "8.8.8.8, not-an-ip"}
        client = type("C", (), {"host": "10.0.0.1"})()

    assert public_form.caller_address(Req(), settings) == "8.8.8.8"


def test_all_private_hops_fall_back_to_the_peer():
    class Req:
        headers = {"x-forwarded-for": "10.1.2.3, 10.0.0.5"}
        client = type("C", (), {"host": "10.0.0.1"})()

    assert public_form.caller_address(Req(), settings) == "10.0.0.1"


def test_an_untrusted_deployment_ignores_the_header(monkeypatch):
    monkeypatch.setattr(settings, "TRUST_PROXY_HEADERS", "0")

    class Req:
        headers = {"x-forwarded-for": "203.0.113.9"}
        client = type("C", (), {"host": "10.0.0.1"})()

    assert public_form.caller_address(Req(), settings) == "10.0.0.1"


# --- validation -------------------------------------------------------


def test_a_blank_message_is_refused_by_field():
    with pytest.raises(Exception) as refusal:
        public_form.validate_submission({"message": "   "}, settings)
    assert getattr(refusal.value, "field", None) == "message"


def test_a_message_the_analysis_would_refuse_is_refused_at_the_door():
    with pytest.raises(Exception) as refusal:
        public_form.validate_submission({"message": "@bob@mastodon"}, settings)
    assert getattr(refusal.value, "field", None) == "message"


def test_a_malformed_email_is_refused_by_field():
    with pytest.raises(Exception) as refusal:
        public_form.validate_submission({"message": "Slow", "email": "nope"}, settings)
    assert getattr(refusal.value, "field", None) == "email"


def test_an_out_of_range_rating_is_dropped_not_refused():
    shaped = public_form.validate_submission({"message": "Slow", "rating": 9}, settings)
    assert shaped["rating"] is None


def test_a_formula_leading_name_is_neutralised_for_export():
    shaped = public_form.validate_submission({"message": "Slow", "name": "=SUM(A1)"}, settings)
    assert shaped["name"].startswith("'")


# --- the door and the route ------------------------------------------


def test_a_closed_door_is_404_and_still_meters_the_request():
    db = StubDb(flag=False)
    response = _post(_client(db))

    assert response.status_code == 404
    gate, params = db.rpc_calls[0]
    assert gate == "public_request_gate" and params["p_workspace_id"] is None
    assert all(name != "public_submission_attempt" for name, _ in db.rpc_calls)


def test_a_weak_slug_is_the_same_404_even_when_the_door_is_open():
    db = StubDb(slug=WEAK)
    response = _post(_client(db), slug=WEAK)

    assert response.status_code == 404
    assert all(name != "public_submission_attempt" for name, _ in db.rpc_calls)


def test_an_open_door_reaches_the_admission():
    db = StubDb()
    response = _post(_client(db))

    assert response.status_code == 201
    assert [name for name, _ in db.rpc_calls] == ["public_request_gate", "public_submission_attempt"]


def test_a_validation_refusal_is_metered():
    """Metering happens before validation, so a 400 costs the caller a unit."""
    db = StubDb()
    response = _post(_client(db), message="   ")

    assert response.status_code == 400
    assert db.rpc_calls[0][0] == "public_request_gate"


def test_the_retry_after_header_is_exposed_to_the_browser():
    db = StubDb(gate={"decision": "over_budget", "wait_seconds": 1800})
    response = _client(db).post(
        f"/api/public/{SLUG}/feedback",
        json={"message": "Slow"},
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == 429
    assert "retry-after" in response.headers.get("access-control-expose-headers", "").lower()


def test_a_publishable_key_deployment_refuses_rather_than_failing_per_submission(monkeypatch):
    from app import database

    monkeypatch.setattr(database, "using_service_role", False)
    response = _post(_client(StubDb()))

    assert response.status_code == 503


def test_an_over_budget_caller_is_429_with_the_wait_in_both_places():
    db = StubDb(gate={"decision": "over_budget", "wait_seconds": 1800})
    response = _post(_client(db))

    assert response.status_code == 429
    assert response.headers["retry-after"] == "1800"
    assert "minute" in response.json()["detail"]["message"]


def test_a_stored_submission_is_201_with_only_the_status():
    response = _post(_client(StubDb()))

    assert response.status_code == 201
    assert response.json() == {"status": "accepted"}


def test_a_repeat_is_201_and_says_nothing_about_it():
    db = StubDb(admit={"decision": "repeat", "wait_seconds": 0})
    response = _post(_client(db))

    assert response.status_code == 201
    assert response.json() == {"status": "accepted"}


def test_an_admission_that_finds_the_window_full_is_429():
    db = StubDb(admit={"decision": "rate_limited", "wait_seconds": 900})
    response = _post(_client(db))

    assert response.status_code == 429
    assert response.headers["retry-after"] == "900"


def test_the_route_ignores_a_bearer_token_and_a_workspace_header():
    client = _client(StubDb())
    response = client.post(
        f"/api/public/{SLUG}/feedback",
        json={"message": "Slow"},
        headers={"Authorization": "Bearer nonsense", "X-Workspace-Id": "ws-other"},
    )

    assert response.status_code == 201


def test_a_missing_salt_is_503_and_degrades_health(monkeypatch):
    monkeypatch.setattr(settings, "PUBLIC_RATE_LIMIT_SALT", "")
    client = _client(StubDb())

    refused = _post(client)
    health = client.get("/health")

    assert refused.status_code == 503
    assert health.status_code == 503
    assert health.json()["detail"]["code"] == "degraded"
    assert "PUBLIC_RATE_LIMIT_SALT" in health.json()["detail"]["message"]


def test_a_body_over_the_ceiling_is_413_and_the_app_survives():
    client = _client(StubDb())
    oversized = {"message": "x" * (40 * 1024)}

    response = client.post(f"/api/public/{SLUG}/feedback", json=oversized)

    assert response.status_code == 413
    assert response.json()["detail"]["field"] == "body"
    assert client.get("/health").status_code == 200


def test_a_chunked_body_over_the_ceiling_is_413_not_400():
    """The ceiling must answer, not FastAPI's parser (review-01 R-01)."""
    client = _client(StubDb())

    def chunks():
        for _ in range(64):
            yield b"x" * 1024

    response = client.post(
        f"/api/public/{SLUG}/feedback",
        content=chunks(),
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "invalid_input"
