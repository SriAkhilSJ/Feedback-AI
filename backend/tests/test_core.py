"""Core helpers: redaction, token shapes, connectivity and the filter API."""

from types import SimpleNamespace

import pytest

from app.config import Settings, settings
from app.core.errors import AppError, forbidden, invalid_input, not_found
from app.core.redaction import contains_identifier, redact
from app.core.scope import (
    EmptyQuery,
    scope,
    scope_children,
    scope_public,
    scope_user,
    scoped_delete_where,
    scoped_update,
)
from app import database as database_module
from app.database import check_database_connection, get_db, get_database, get_token_user
from app.services.workspaces import create_workspace_with_owner
from conftest import TOKEN_OWNER, USER_OWNER, WORKSPACE_A, WORKSPACE_B


def test_allowed_origins_are_split_and_trimmed():
    configured = Settings(ALLOWED_ORIGINS="http://a.test, http://b.test ,")

    assert configured.allowed_origins == ["http://a.test", "http://b.test"]


def test_app_settings_expose_a_version():
    assert settings.VERSION
    assert settings.APP_NAME


def test_redact_removes_every_identifier_shape():
    redacted = redact("Mail ada@example.com, call +1 (415) 555-2671 or @ada about 1234567890")

    assert "ada@example.com" not in redacted
    assert "555-2671" not in redacted
    assert "@ada" not in redacted
    assert "1234567890" not in redacted
    assert redacted.count("[redacted]") == 4


def test_contains_identifier_sees_each_shape_and_ignores_clean_text():
    assert contains_identifier("ada@example.com") is True
    assert contains_identifier("call +1 (415) 555-2671") is True
    assert contains_identifier("thanks @ada") is True
    assert contains_identifier("order 1234567") is True
    assert contains_identifier("the coffee was good") is False
    assert contains_identifier("") is False


def test_redact_of_empty_text_is_empty():
    assert redact("") == ""


def test_error_factories_carry_code_and_status():
    assert forbidden("no", action="run analysis").status_code == 403
    assert invalid_input("name", "needed").status_code == 422
    assert not_found().status_code == 404
    assert invalid_input("name", "needed").field == "name"


def test_get_db_returns_the_module_client():
    assert get_db() is database_module.supabase_client
    assert get_database() is database_module.supabase_client


def test_token_user_is_read_for_a_valid_token(fake_db):
    user = get_token_user(fake_db, TOKEN_OWNER)

    assert user == {"id": USER_OWNER, "email": "owner@alpha.test"}


def test_token_user_is_none_for_an_invalid_or_empty_token(fake_db):
    assert get_token_user(fake_db, "nope") is None
    assert get_token_user(fake_db, "") is None
    assert get_token_user(None, TOKEN_OWNER) is None


def test_token_user_is_read_from_an_object_shaped_response(fake_db, monkeypatch):
    response = SimpleNamespace(user=SimpleNamespace(id=USER_OWNER, email="owner@alpha.test"))
    monkeypatch.setattr(fake_db, "auth", SimpleNamespace(get_user=lambda token: response))

    assert get_token_user(fake_db, "any") == {"id": USER_OWNER, "email": "owner@alpha.test"}


def test_token_user_is_none_when_the_client_returns_no_user(fake_db, monkeypatch):
    monkeypatch.setattr(fake_db, "auth", SimpleNamespace(get_user=lambda token: {"user": None}))

    assert get_token_user(fake_db, "any") is None


def test_connectivity_is_true_after_a_real_query(fake_db):
    assert check_database_connection(fake_db) is True


def test_connectivity_is_false_without_a_client():
    assert check_database_connection(None) is False


def test_connectivity_is_false_when_the_query_fails(fake_db, monkeypatch):
    def explode(*args, **kwargs):
        raise RuntimeError("connection refused")

    monkeypatch.setattr(fake_db, "table", explode)

    assert check_database_connection(fake_db) is False


def test_scope_filters_to_the_sessions_workspace(fake_db, owner_session):
    fake_db.rows("feedback_records").extend(
        [
            {"id": "fb-a", "workspace_id": WORKSPACE_A, "text": "mine"},
            {"id": "fb-b", "workspace_id": WORKSPACE_B, "text": "theirs"},
        ]
    )

    rows = scope(fake_db, owner_session, "feedback_records").execute().data

    assert [row["id"] for row in rows] == ["fb-a"]


def test_scope_refuses_to_run_without_a_client(owner_session):
    with pytest.raises(AppError):
        scope(None, owner_session, "feedback_records").execute()


def test_scope_user_reads_only_the_callers_rows(fake_db, owner_session):
    fake_db.rows("memberships").append(
        {"id": "mem-x", "workspace_id": WORKSPACE_B, "user_id": "someone-else", "role": "owner"}
    )

    rows = scope_user(fake_db, owner_session, "memberships").execute().data

    assert rows
    assert all(row["user_id"] == USER_OWNER for row in rows)


def test_scope_public_resolves_the_workspace_from_the_slug(fake_db):
    query, workspace = scope_public(fake_db, "alpha-coffee", "feedback_records")

    assert workspace["id"] == WORKSPACE_A
    assert query.execute().data == []


def test_scope_public_refuses_an_unknown_slug(fake_db):
    with pytest.raises(AppError) as failure:
        scope_public(fake_db, "no-such-slug", "feedback_records")

    assert failure.value.status_code == 404


def test_scope_children_matches_only_visible_parents(fake_db, owner_session):
    fake_db.rows("import_runs").extend(
        [
            {"id": "run-a", "workspace_id": WORKSPACE_A, "state": "completed"},
            {"id": "run-b", "workspace_id": WORKSPACE_B, "state": "completed"},
        ]
    )
    fake_db.rows("import_run_files").extend(
        [
            {"id": "f1", "workspace_id": WORKSPACE_A, "run_id": "run-a", "file_name": "a.csv"},
            {"id": "f2", "workspace_id": WORKSPACE_B, "run_id": "run-b", "file_name": "b.csv"},
        ]
    )

    rows = scope_children(fake_db, owner_session, "import_run_files", "import_runs", "run_id").execute().data

    assert [row["id"] for row in rows] == ["f1"]


def test_scope_children_is_empty_when_the_parent_set_is_empty(fake_db, owner_session):
    query = scope_children(fake_db, owner_session, "import_run_files", "import_runs", "run_id")

    assert isinstance(query, EmptyQuery)
    assert query.execute().data == []


def test_scoped_update_only_touches_the_sessions_row(fake_db, owner_session):
    fake_db.rows("import_runs").extend(
        [
            {"id": "run-a", "workspace_id": WORKSPACE_A, "state": "queued"},
            {"id": "run-b", "workspace_id": WORKSPACE_B, "state": "queued"},
        ]
    )

    updated = scoped_update(fake_db, owner_session, "import_runs", "run-b", {"state": "completed"})

    assert updated == []
    assert fake_db.rows("import_runs")[1]["state"] == "queued"


def test_scoped_delete_where_removes_only_matching_rows(fake_db, owner_session):
    fake_db.rows("trend_points").extend(
        [
            {"id": "tr-1", "workspace_id": WORKSPACE_A, "run_id": "run-a"},
            {"id": "tr-2", "workspace_id": WORKSPACE_A, "run_id": "run-x"},
            {"id": "tr-3", "workspace_id": WORKSPACE_B, "run_id": "run-a"},
        ]
    )

    removed = scoped_delete_where(fake_db, owner_session, "trend_points", run_id="run-a")

    assert removed == 1
    assert [row["id"] for row in fake_db.rows("trend_points")] == ["tr-2", "tr-3"]


def test_workspace_creation_writes_both_rows_through_the_function_that_can():
    """BR7.7: one call into Postgres, so the pair cannot half-land."""
    calls = []

    class RpcClient:
        def rpc(self, name, params):
            calls.append((name, params))
            return SimpleNamespace(execute=lambda: SimpleNamespace(data=[]))

    create_workspace_with_owner(
        RpcClient(),
        {
            "id": "ws-x",
            "name": "X",
            "slug": "x-abc",
            "description": None,
            "owner_user_id": USER_OWNER,
        },
        {"id": "mem-x", "workspace_id": "ws-x", "user_id": USER_OWNER, "role": "owner"},
    )

    assert [name for name, _ in calls] == ["create_workspace_with_owner"]
    params = calls[0][1]
    assert params["p_workspace_id"] == "ws-x"
    assert params["p_membership_id"] == "mem-x"
    assert params["p_owner_user_id"] == USER_OWNER


def test_workspace_creation_forgets_the_row_when_the_membership_fails(fake_db):
    """Without an RPC the compensating delete is what keeps the promise."""
    fake_db.fail_on("memberships", "insert", RuntimeError("membership insert failed"))

    with pytest.raises(RuntimeError):
        create_workspace_with_owner(
            fake_db,
            {
                "id": "ws-y",
                "name": "Y",
                "slug": "y-abc",
                "description": None,
                "owner_user_id": USER_OWNER,
            },
            {"id": "mem-y", "workspace_id": "ws-y", "user_id": USER_OWNER, "role": "owner"},
        )

    assert all(row["id"] != "ws-y" for row in fake_db.rows("workspaces"))


def test_an_unexpected_failure_returns_a_shaped_500_without_personal_data():
    from fastapi.testclient import TestClient

    from app.main import create_app

    application = create_app()

    @application.get("/boom")
    def boom() -> dict:
        raise RuntimeError("ada@example.com exploded")

    response = TestClient(application, raise_server_exceptions=False).get("/boom")

    assert response.status_code == 500
    assert response.json()["detail"]["code"] == "internal_error"
    assert "ada@example.com" not in response.text
