"""Membership routes: the role matrix, and the owner who cannot be moved (BR10.1–BR10.5).

These run against the shared ``fake_db`` rather than a bespoke double, because the
thing under test is the whole path: token → session → role → scoped write. A
hand-written double would have to re-implement `resolve_session`, which is exactly
where the last three failures hid.
"""

from conftest import WORKSPACE_A, WORKSPACE_B


def _member_row(fake_db, member_id):
    return next(row for row in fake_db.rows("memberships") if row["id"] == member_id)


def _role(fake_db, member_id):
    return _member_row(fake_db, member_id)["role"]


def _has(fake_db, member_id):
    return any(row["id"] == member_id for row in fake_db.rows("memberships"))


# --- the list ---------------------------------------------------------


def test_the_member_list_puts_the_owner_first(client, owner_headers, fake_db):
    response = client.get(f"/api/workspaces/{WORKSPACE_A}/members", headers=owner_headers)

    assert response.status_code == 200
    body = response.json()
    assert body[0]["role"] == "owner"
    assert body[0]["isYou"] is True
    assert len(body) == 3  # owner, admin, member — nothing from workspace B


def test_a_member_may_read_the_list(client, member_headers):
    assert client.get(f"/api/workspaces/{WORKSPACE_A}/members", headers=member_headers).status_code == 200


def test_no_session_is_refused(client):
    assert client.get(f"/api/workspaces/{WORKSPACE_A}/members").status_code == 401


def test_the_list_of_another_workspace_is_404(client, owner_headers):
    assert client.get(f"/api/workspaces/{WORKSPACE_B}/members", headers=owner_headers).status_code == 404


# --- changing a role --------------------------------------------------


def test_an_admin_may_change_a_member_role(client, admin_headers, fake_db):
    response = client.patch(
        f"/api/workspaces/{WORKSPACE_A}/members/mem-member",
        json={"role": "admin"},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json() == {"memberId": "mem-member", "role": "admin"}
    assert _role(fake_db, "mem-member") == "admin"


def test_a_member_may_not_change_a_role(client, member_headers, fake_db):
    response = client.patch(
        f"/api/workspaces/{WORKSPACE_A}/members/mem-member",
        json={"role": "admin"},
        headers=member_headers,
    )

    assert response.status_code == 403
    assert _role(fake_db, "mem-member") == "member"


def test_the_owner_cannot_be_demoted(client, admin_headers, fake_db):
    response = client.patch(
        f"/api/workspaces/{WORKSPACE_A}/members/mem-owner",
        json={"role": "member"},
        headers=admin_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "forbidden"
    assert _role(fake_db, "mem-owner") == "owner"


def test_ownership_is_not_an_assignable_role(client, owner_headers, fake_db):
    response = client.patch(
        f"/api/workspaces/{WORKSPACE_A}/members/mem-member",
        json={"role": "owner"},
        headers=owner_headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"]["field"] == "role"
    assert _role(fake_db, "mem-member") == "member"


def test_an_unknown_member_is_404(client, owner_headers):
    assert (
        client.patch(
            f"/api/workspaces/{WORKSPACE_A}/members/mem-nobody",
            json={"role": "admin"},
            headers=owner_headers,
        ).status_code
        == 404
    )


# --- removal ----------------------------------------------------------


def test_the_owner_cannot_be_removed(client, owner_headers, fake_db):
    response = client.delete(f"/api/workspaces/{WORKSPACE_A}/members/mem-owner", headers=owner_headers)

    assert response.status_code == 403
    assert _has(fake_db, "mem-owner")


def test_an_admin_can_remove_a_member(client, admin_headers, fake_db):
    response = client.delete(f"/api/workspaces/{WORKSPACE_A}/members/mem-member", headers=admin_headers)

    assert response.status_code == 204
    assert not _has(fake_db, "mem-member")


def test_an_admin_can_remove_another_admin(client, owner_headers, fake_db):
    """BR10.2: the pyramid is one-way — an admin administers admins, not owners."""
    response = client.delete(f"/api/workspaces/{WORKSPACE_A}/members/mem-admin", headers=owner_headers)

    assert response.status_code == 204
    assert not _has(fake_db, "mem-admin")


def test_a_member_may_not_remove_anyone(client, member_headers, fake_db):
    response = client.delete(f"/api/workspaces/{WORKSPACE_A}/members/mem-admin", headers=member_headers)

    assert response.status_code == 403
    assert _has(fake_db, "mem-admin")


def test_a_membership_in_another_workspace_is_404(client, owner_headers):
    assert (
        client.delete(f"/api/workspaces/{WORKSPACE_B}/members/mem-outsider", headers=owner_headers).status_code
        == 404
    )


# --- leaving ----------------------------------------------------------


def test_the_owner_cannot_leave(client, owner_headers, fake_db):
    response = client.delete(f"/api/workspaces/{WORKSPACE_A}/members/me", headers=owner_headers)

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "forbidden"
    assert _has(fake_db, "mem-owner")


def test_a_member_can_leave(client, member_headers, fake_db):
    response = client.delete(f"/api/workspaces/{WORKSPACE_A}/members/me", headers=member_headers)

    assert response.status_code == 204
    assert not _has(fake_db, "mem-member")
    # Nobody else leaves with them.
    assert _has(fake_db, "mem-owner") and _has(fake_db, "mem-admin")
