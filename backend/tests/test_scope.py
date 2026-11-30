"""Two tenants: no read and no write crosses the boundary (BR7.3, NFR2)."""

import pytest

from app.core.errors import AppError
from app.core.scope import scoped_insert
from conftest import WORKSPACE_A, WORKSPACE_B, uploads_payload


def _run(client, headers, name="good.csv"):
    body = (
        b'text,date\n"Support was slow",2024-11-01\n"Support was slow",2024-11-02\n'
    )
    return client.post("/api/feedback/run", headers=headers, files=uploads_payload({name: body}, [name]))


def test_a_run_is_invisible_to_the_other_workspace(client, owner_headers, outsider_headers, run_queue):
    run_id = _run(client, owner_headers).json()["runId"]
    run_queue.run_all()

    response = client.get(f"/api/feedback/runs/{run_id}", headers=outsider_headers)

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "not_found"


def test_records_do_not_appear_in_the_other_workspace(client, owner_headers, outsider_headers, run_queue):
    _run(client, owner_headers)
    run_queue.run_all()

    mine = client.get("/api/feedback", headers=owner_headers).json()
    theirs = client.get("/api/feedback", headers=outsider_headers).json()

    assert mine["total"] == 2
    assert theirs["total"] == 0
    assert theirs["records"] == []


def test_the_other_workspace_dashboard_stays_empty(client, owner_headers, outsider_headers, run_queue):
    _run(client, owner_headers)
    run_queue.run_all()

    body = client.get("/api/dashboard", headers=outsider_headers).json()

    assert body["empty"] is True
    assert body["loved"] == []
    assert body["complained"] == []


def test_each_workspace_keeps_its_own_theme_identity(client, owner_headers, outsider_headers, run_queue):
    _run(client, owner_headers)
    run_queue.run_all()
    _run(client, outsider_headers)
    run_queue.run_all()

    mine = client.get("/api/dashboard", headers=owner_headers).json()
    theirs = client.get("/api/dashboard", headers=outsider_headers).json()

    assert mine["runId"] != theirs["runId"]
    assert mine["complained"][0]["themeId"] != theirs["complained"][0]["themeId"]


def test_a_write_naming_another_workspace_is_refused(owner_session, fake_db):
    with pytest.raises(AppError) as failure:
        scoped_insert(
            fake_db,
            owner_session,
            "feedback_records",
            {"id": "fb-cross", "workspace_id": WORKSPACE_B, "text": "cross-tenant"},
        )

    assert failure.value.status_code == 403
    assert failure.value.field == "workspace_id"


def test_a_write_without_a_workspace_is_stamped_with_the_sessions(owner_session, fake_db):
    stored = scoped_insert(
        fake_db, owner_session, "feedback_records", {"id": "fb-ok", "text": "mine"}
    )

    assert stored["workspace_id"] == WORKSPACE_A
    assert all(row["workspace_id"] == WORKSPACE_A for row in fake_db.rows("feedback_records"))
