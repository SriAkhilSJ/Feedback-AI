"""Route contracts: happy path, 401, 403 and a validation failure on each."""

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.database import get_database
from app.main import create_app
from app.services import runs as runs_service
from conftest import TOKEN_MEMBER, TOKEN_NEW, USER_NEW, WORKSPACE_A, uploads_payload


def test_health_reports_connectivity_from_a_real_query(client):
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["database_connected"] is True


def test_health_is_degraded_when_the_database_is_unreachable():
    """Degraded is a 503: a deploy gate must fail on it, not read a 200 body."""
    application = create_app()
    application.dependency_overrides[get_database] = lambda: None
    response = TestClient(application).get("/health")

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "degraded"


def test_root_names_the_system(client):
    body = client.get("/").json()

    assert body["documentation"] == "/docs"
    assert body["version"]


def test_auth_me_returns_the_user_and_the_resolved_workspace(client, owner_headers):
    body = client.get("/api/auth/me", headers=owner_headers).json()

    assert body["user"]["email"] == "owner@alpha.test"
    assert body["workspace"]["id"] == WORKSPACE_A
    assert body["workspace"]["role"] == "owner"
    assert len(body["memberships"]) == 1


def test_auth_me_without_a_token_is_401(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "unauthenticated"


def test_auth_me_with_an_invalid_token_is_401(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer nonsense"})

    assert response.status_code == 401


def test_a_token_with_no_membership_cannot_select_a_workspace(client):
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {TOKEN_NEW}"})

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "forbidden"


def test_naming_a_workspace_the_caller_does_not_belong_to_is_403(client):
    headers = {"Authorization": "Bearer token-owner", "X-Workspace-Id": "ws-b"}

    response = client.get("/api/auth/me", headers=headers)

    assert response.status_code == 403
    assert response.json()["detail"]["field"] == "select_workspace"


def test_workspaces_lists_roles_for_an_existing_member(client, owner_headers):
    body = client.get("/api/workspaces", headers=owner_headers).json()

    assert len(body) == 1
    assert body[0]["id"] == WORKSPACE_A
    assert body[0]["role"] == "owner"


def test_workspaces_is_empty_for_an_account_with_none(client):
    response = client.get("/api/workspaces", headers={"Authorization": f"Bearer {TOKEN_NEW}"})

    assert response.status_code == 200
    assert response.json() == []


def test_creating_a_workspace_makes_the_caller_its_owner(client, fake_db):
    response = client.post(
        "/api/workspaces",
        headers={"Authorization": f"Bearer {TOKEN_NEW}"},
        json={"name": "  Gamma Studio  ", "description": "A new tenancy"},
    )

    assert response.status_code == 201
    created = response.json()
    assert created["name"] == "Gamma Studio"
    assert created["role"] == "owner"

    membership = next(
        row for row in fake_db.rows("memberships") if row["workspace_id"] == created["id"]
    )
    assert membership["user_id"] == USER_NEW
    assert membership["role"] == "owner"


def test_creating_a_workspace_without_a_name_names_the_field(client):
    response = client.post(
        "/api/workspaces",
        headers={"Authorization": f"Bearer {TOKEN_NEW}"},
        json={"name": "   "},
    )

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "name"


def test_a_too_long_workspace_name_names_the_field(client):
    response = client.post(
        "/api/workspaces",
        headers={"Authorization": f"Bearer {TOKEN_NEW}"},
        json={"name": "x" * 200},
    )

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "name"


def test_deleting_a_workspace_is_owner_only(client, member_headers):
    response = client.delete(f"/api/workspaces/{WORKSPACE_A}", headers=member_headers)

    assert response.status_code == 403


def test_an_admin_may_not_delete_the_workspace(client, admin_headers, fake_db):
    """An admin runs the analysis; only the owner may destroy the workspace."""
    response = client.delete(f"/api/workspaces/{WORKSPACE_A}", headers=admin_headers)

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "forbidden"
    assert any(row["id"] == WORKSPACE_A for row in fake_db.rows("workspaces"))


def test_a_membership_failure_leaves_no_workspace(app, fake_db):
    """BR7.7: the two writes are one unit, so a failure leaves neither."""
    fake_db.fail_on("memberships", "insert", RuntimeError("membership insert failed"))

    response = TestClient(app, raise_server_exceptions=False).post(
        "/api/workspaces",
        headers={"Authorization": f"Bearer {TOKEN_NEW}"},
        json={"name": "Orphan Studio"},
    )

    assert response.status_code == 500
    assert response.json()["detail"]["code"] == "internal_error"
    assert all(row["name"] != "Orphan Studio" for row in fake_db.rows("workspaces"))
    assert len(fake_db.rows("workspaces")) == 2


def test_the_owner_can_delete_their_workspace(client, owner_headers, fake_db):
    """The owner confirms by slug; the row and its children go (BR10.9, BR10.10)."""
    slug = next(row["slug"] for row in fake_db.rows("workspaces") if row["id"] == WORKSPACE_A)

    response = client.delete(
        f"/api/workspaces/{WORKSPACE_A}?confirm={slug}", headers=owner_headers
    )

    assert response.status_code == 204
    assert all(row["id"] != WORKSPACE_A for row in fake_db.rows("workspaces"))


def test_a_delete_without_the_confirmation_is_refused(client, owner_headers, fake_db):
    response = client.delete(f"/api/workspaces/{WORKSPACE_A}", headers=owner_headers)

    assert response.status_code == 400
    assert response.json()["detail"]["field"] == "confirmation"
    assert any(row["id"] == WORKSPACE_A for row in fake_db.rows("workspaces"))


def test_the_confirmation_refusal_echoes_nothing_and_logs_nothing(client, owner_headers, caplog, fake_db):
    """NFR-S10: the field is free text and may carry a customer's name pasted into it."""
    submitted = "<script>alert(1)</script>"

    with caplog.at_level("DEBUG", logger="app"):
        response = client.delete(
            f"/api/workspaces/{WORKSPACE_A}?confirm={submitted}", headers=owner_headers
        )

    assert response.status_code == 400
    assert submitted not in response.text
    assert not any(submitted in record.getMessage() for record in caplog.records)
    line = next(r.getMessage() for r in caplog.records if "[delete]" in r.getMessage())
    assert "outcome=refused" in line and "reason=confirmation" in line


def test_an_admin_is_logged_as_denied_and_leaves_the_workspace_alone(client, admin_headers, fake_db, caplog):
    slug = next(row["slug"] for row in fake_db.rows("workspaces") if row["id"] == WORKSPACE_A)

    with caplog.at_level("INFO", logger="app.routes.workspaces"):
        response = client.delete(f"/api/workspaces/{WORKSPACE_A}?confirm={slug}", headers=admin_headers)

    assert response.status_code == 403
    assert any(row["id"] == WORKSPACE_A for row in fake_db.rows("workspaces"))
    line = next(r.getMessage() for r in caplog.records if "[delete]" in r.getMessage())
    assert "outcome=denied" in line and "role=admin" in line


def test_a_second_delete_finds_no_workspace_left(client, owner_headers, fake_db):
    """BR10.11, corrected: after the cascade the caller belongs to no workspace.

    The design expected `404` on the second attempt. That answer is unreachable: the
    membership row goes with the workspace, so the next request has no session at all
    and is refused with the same 403 that greets any account with no workspace. The
    honest assertion is the one that happens.
    """
    slug = next(row["slug"] for row in fake_db.rows("workspaces") if row["id"] == WORKSPACE_A)

    first = client.delete(f"/api/workspaces/{WORKSPACE_A}?confirm={slug}", headers=owner_headers)
    second = client.delete(f"/api/workspaces/{WORKSPACE_A}?confirm={slug}", headers=owner_headers)

    assert first.status_code == 204
    assert second.status_code == 403
    assert second.json()["detail"]["field"] == "create_workspace"


def test_a_delete_with_the_wrong_confirmation_is_refused(client, owner_headers, fake_db):
    response = client.delete(
        f"/api/workspaces/{WORKSPACE_A}?confirm=not-the-slug", headers=owner_headers
    )

    assert response.status_code == 400
    assert any(row["id"] == WORKSPACE_A for row in fake_db.rows("workspaces"))


def test_a_delete_with_no_session_is_401(client):
    assert client.delete(f"/api/workspaces/{WORKSPACE_A}?confirm=alpha-coffee").status_code == 401


def test_a_database_failure_on_the_delete_is_503_and_keeps_the_workspace(
    client, owner_headers, fake_db, caplog
):
    """NFR-RL2: a failed delete leaves the workspace as it was, and says so.

    The status matters as much as the survival: `500` tells the caller their request was
    wrong, when in fact the store was.
    """
    slug = next(row["slug"] for row in fake_db.rows("workspaces") if row["id"] == WORKSPACE_A)
    fake_db.fail_on("workspaces", "delete", RuntimeError("connection dropped"))

    with caplog.at_level("INFO", logger="app.routes.workspaces"):
        response = client.delete(f"/api/workspaces/{WORKSPACE_A}?confirm={slug}", headers=owner_headers)

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "database_unavailable"
    assert any(row["id"] == WORKSPACE_A for row in fake_db.rows("workspaces"))
    line = next(r.getMessage() for r in caplog.records if "[delete]" in r.getMessage())
    assert "outcome=failed" in line and "reason=RuntimeError" in line


def test_dashboard_with_no_completed_run_is_the_empty_state(client, owner_headers):
    body = client.get("/api/dashboard", headers=owner_headers).json()

    assert body["runId"] is None
    assert body["empty"] is True
    assert body["metrics"]["csat"] is None
    assert body["loved"] == []
    assert body["message"]


def test_dashboard_requires_a_session(client):
    assert client.get("/api/dashboard").status_code == 401


def test_dashboard_serves_both_views_after_a_run(client, owner_headers, csv_folder, run_queue):
    client.post(
        "/api/feedback/run", headers=owner_headers, files=uploads_payload(csv_folder, ["good.csv"])
    )
    run_queue.run_all()

    body = client.get("/api/dashboard", headers=owner_headers).json()

    assert body["empty"] is False
    assert body["runId"]
    assert [theme["title"] for theme in body["complained"]] == ["Support was slow"]
    assert [theme["title"] for theme in body["loved"]] == ["I love the"]
    assert body["metrics"]["records"] == 6
    assert body["recommendations"]
    assert body["trends"] == []


def test_recommendations_are_the_complaint_view_in_rank_order(
    client, owner_headers, stub_provider, run_queue
):
    """BR5.6: one action per theme the complaint panel shows, in that order.

    Three complaint topics carry 3, 2 and 1 mention. The two at or above the
    threshold are the complaint view; the third is hidden by BR5.3 and must get
    no action. The order comes from the theme rank, never from the row id.
    """
    topics = {
        "Billing trouble": "Billing",
        "Slow support": "Support",
        "Late parcel": "Delivery",
    }
    phrases = {"Billing trouble": "double charged", "Slow support": "slow reply", "Late parcel": "late parcel"}
    rows = (
        [(topic, f"{topic} {index}") for topic in ["Billing trouble"] for index in range(3)]
        + [(topic, f"{topic} {index}") for topic in ["Slow support"] for index in range(2)]
        + [("Late parcel", "Late parcel")]
    )
    for topic, text in rows:
        stub_provider.overrides[text] = {
            "score": -0.8,
            "category": topics[topic],
            "key_phrase": phrases[topic],
        }

    csv_text = "\n".join(
        ["text,date,rating,customer_name"]
        + [
            f'"{text}",2024-11-0{index + 1},1,Ada Lovelace'
            for index, (_, text) in enumerate(rows)
        ]
    )

    client.post(
        "/api/feedback/run",
        headers=owner_headers,
        files=[("files", ("rank.csv", csv_text.encode("utf-8"), "text/csv"))],
    )
    run_queue.run_all()

    body = client.get("/api/dashboard", headers=owner_headers).json()

    assert [theme["title"] for theme in body["complained"]] == ["Double charged", "Slow reply"]
    assert [rec["themeId"] for rec in body["recommendations"]] == [
        theme["themeId"] for theme in body["complained"]
    ]


def test_the_two_views_are_returned_with_equal_shape(client, owner_headers, csv_folder, run_queue):
    client.post(
        "/api/feedback/run", headers=owner_headers, files=uploads_payload(csv_folder, ["good.csv"])
    )
    run_queue.run_all()

    body = client.get("/api/dashboard", headers=owner_headers).json()

    assert set(body["loved"][0].keys()) == set(body["complained"][0].keys())


def test_a_second_run_reports_only_the_file_it_imported(
    client, owner_headers, csv_folder, run_queue
):
    """The defect a person hits with a second CSV: the same report again.

    Every run used to analyse (and report) the whole workspace, so uploading a
    different file reproduced the previous totals. A run now reports the records
    it imported.
    """
    client.post(
        "/api/feedback/run", headers=owner_headers, files=uploads_payload(csv_folder, ["good.csv"])
    )
    run_queue.run_all()

    first = client.get("/api/dashboard", headers=owner_headers).json()
    assert first["metrics"]["records"] == 6

    extra = b'text,date,customer_name\n"Support was slow yet again",2024-12-01,Zoe\n'
    client.post(
        "/api/feedback/run",
        headers=owner_headers,
        files=uploads_payload({"extra.csv": extra}, ["extra.csv"]),
    )
    run_queue.run_all()

    second = client.get("/api/dashboard", headers=owner_headers).json()

    assert second["metrics"]["records"] == 1
    assert second["metrics"]["records"] != first["metrics"]["records"]


def test_a_second_run_produces_trends_against_the_first(
    client, owner_headers, csv_folder, run_queue
):
    client.post(
        "/api/feedback/run", headers=owner_headers, files=uploads_payload(csv_folder, ["good.csv"])
    )
    run_queue.run_all()

    extra = b'text,date,customer_name\n"Support was slow yet again",2024-12-01,Zoe\n'
    client.post(
        "/api/feedback/run",
        headers=owner_headers,
        files=uploads_payload({"extra.csv": extra}, ["extra.csv"]),
    )
    run_queue.run_all()

    body = client.get("/api/dashboard", headers=owner_headers).json()

    assert body["trends"]
    assert body["trends"][0]["direction"] == "up"
    assert body["trends"][0]["themeLabel"] == "Support was slow"


def test_no_trends_are_drawn_against_a_run_that_analysed_nothing(
    client, owner_headers, csv_folder, fake_db, run_queue
):
    """A previous run with no results is not a measurement to compare against.

    A run that only skipped duplicates used to end completed with zero results.
    Comparing against it reported every theme as +100%, which reads as a spike
    that never happened.
    """
    client.post(
        "/api/feedback/run", headers=owner_headers, files=uploads_payload(csv_folder, ["good.csv"])
    )
    run_queue.run_all()

    # Make the completed run look like the legacy duplicate-only run: no results.
    fake_db.rows("analysis_results").clear()

    extra = b'text,date,customer_name\n"Support was slow yet again",2024-12-01,Zoe\n'
    client.post(
        "/api/feedback/run",
        headers=owner_headers,
        files=uploads_payload({"extra.csv": extra}, ["extra.csv"]),
    )
    run_queue.run_all()

    body = client.get("/api/dashboard", headers=owner_headers).json()

    assert body["trends"] == []


def test_trends_survive_two_runs_started_inside_one_clock_tick(
    client, owner_headers, csv_folder, run_queue, monkeypatch
):
    """Two runs created inside one clock tick still compare (BR5.5).

    The platform clock resolves coarse enough (~15 ms) that back-to-back runs can
    carry a microsecond-identical ``started_at``. Ordering by that column alone
    then hid the first run and the dashboard reported no trends, which made the
    unfrozen version of this test fail about one run in three. Freezing the clock
    makes the tie happen every time.
    """
    frozen = datetime.now(timezone.utc)
    monkeypatch.setattr(runs_service, "now_utc", lambda: frozen)

    client.post(
        "/api/feedback/run", headers=owner_headers, files=uploads_payload(csv_folder, ["good.csv"])
    )
    run_queue.run_all()

    extra = b'text,date,customer_name\n"Support was slow yet again",2024-12-01,Zoe\n'
    client.post(
        "/api/feedback/run",
        headers=owner_headers,
        files=uploads_payload({"extra.csv": extra}, ["extra.csv"]),
    )
    run_queue.run_all()

    body = client.get("/api/dashboard", headers=owner_headers).json()

    assert body["trends"]
    assert body["trends"][0]["themeLabel"] == "Support was slow"
    assert body["trends"][0]["direction"] == "up"


def test_feedback_pages_records_for_the_workspace(client, owner_headers, csv_folder, run_queue):
    client.post(
        "/api/feedback/run", headers=owner_headers, files=uploads_payload(csv_folder, ["good.csv"])
    )
    run_queue.run_all()

    body = client.get("/api/feedback?page=1&size=4", headers=owner_headers).json()

    assert body["total"] == 6
    assert len(body["records"]) == 4
    assert body["page"] == 1
    assert body["size"] == 4
    assert body["records"][0]["sentiment"] in {"positive", "negative", "neutral"}


def test_the_second_page_continues_the_listing(client, owner_headers, csv_folder, run_queue):
    client.post(
        "/api/feedback/run", headers=owner_headers, files=uploads_payload(csv_folder, ["good.csv"])
    )
    run_queue.run_all()

    first = client.get("/api/feedback?page=1&size=4", headers=owner_headers).json()
    second = client.get("/api/feedback?page=2&size=4", headers=owner_headers).json()

    assert len(second["records"]) == 2
    first_ids = {row["feedbackId"] for row in first["records"]}
    second_ids = {row["feedbackId"] for row in second["records"]}
    assert first_ids.isdisjoint(second_ids)


def test_an_invalid_page_names_the_field(client, owner_headers):
    response = client.get("/api/feedback?page=0", headers=owner_headers)

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "page"


def test_an_oversized_page_names_the_field(client, owner_headers):
    response = client.get("/api/feedback?size=500", headers=owner_headers)

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "size"


def test_a_body_that_fails_validation_does_not_echo_the_value(client):
    response = client.post(
        "/api/workspaces",
        headers={"Authorization": f"Bearer {TOKEN_NEW}"},
        json={"name": 12345},
    )

    assert response.status_code == 422
    assert "12345" not in response.text


def test_a_caller_in_two_workspaces_must_name_one(client, owner_headers, fake_db):
    from conftest import USER_OWNER

    fake_db.rows("memberships").append(
        {"id": "mem-owner-b", "workspace_id": "ws-b", "user_id": USER_OWNER, "role": "admin"}
    )

    ambiguous = client.get("/api/auth/me", headers={"Authorization": "Bearer token-owner"})
    resolved = client.get("/api/auth/me", headers=owner_headers)

    assert ambiguous.status_code == 403
    assert ambiguous.json()["detail"]["field"] == "select_workspace"
    assert resolved.status_code == 200
    assert resolved.json()["workspace"]["id"] == WORKSPACE_A


def test_deleting_a_workspace_that_is_not_the_sessions_is_404(client, owner_headers):
    response = client.delete("/api/workspaces/ws-b", headers=owner_headers)

    assert response.status_code == 404
