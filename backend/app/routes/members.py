"""Membership routes (FR1.3, BR10.1–BR10.5).

Four operations, and one rule the shared `assert_role` does not know: **the owner is
never demoted, never removed, and cannot leave.** A workspace with no owner is one
nobody can administer or delete, so that check sits beside the role test rather than
being assumed from it.

A membership in another workspace answers 404, never 403 — a 403 would tell a stranger
the id exists somewhere.
"""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Request

from app.core.errors import AppError, invalid_input, not_found
from app.core.session import assert_role, resolve_session
from app.core.scope import scope, scoped_update
from app.database import get_database

router = APIRouter(prefix="/workspaces", tags=["Members"])

ASSIGNABLE_ROLES = ("admin", "member")


def _membership(db: Any, session: Any, member_id: str) -> Dict[str, Any]:
    """One membership in the session's workspace, or 404."""
    rows = (
        scope(db, session, "memberships")
        .eq("id", member_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    if not rows:
        raise not_found("That member does not exist in this workspace.")
    return rows[0]


def _refuse_the_owner(target: Dict[str, Any], action: str) -> None:
    """BR10.1: an owner is not demoted, removed or left behind.

    A `403 forbidden`, not a validation failure: nothing the caller typed is wrong, and
    a client branching on `code` must see a permission refusal. `field` names the thing
    the caller addressed — the member — because that is what the UI highlights.
    """
    if str(target.get("role")) == "owner":
        raise AppError(
            403,
            "forbidden",
            f"The workspace owner cannot be {action}. "
            "Ownership moves only by creating a workspace.",
            field="member",
        )


@router.get("/{workspace_id}/members")
def list_members(
    workspace_id: str,
    request: Request,
    db: Any = Depends(get_database),
) -> List[Dict[str, Any]]:
    """Every member of the caller's workspace. Any role may read this."""
    session = resolve_session(request, db)
    if workspace_id != session.workspace_id:
        raise not_found("That workspace does not exist in this session.")

    rows = scope(db, session, "memberships").execute().data or []
    rows.sort(key=lambda row: (str(row.get("role")) != "owner", str(row.get("created_at") or "")))
    return [
        {
            "memberId": row.get("id"),
            "userId": row.get("user_id"),
            "role": row.get("role"),
            "isYou": str(row.get("user_id")) == str(session.user_id),
        }
        for row in rows
    ]


@router.patch("/{workspace_id}/members/{member_id}")
def change_role(
    workspace_id: str,
    member_id: str,
    body: Dict[str, Any],
    request: Request,
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Change a member's role. Owner or admin; the owner's role is not assignable."""
    session = resolve_session(request, db)
    assert_role(session, ("owner", "admin"), "change a member's role")
    if workspace_id != session.workspace_id:
        raise not_found("That workspace does not exist in this session.")

    role = str(body.get("role") or "").strip().lower()
    if role not in ASSIGNABLE_ROLES:
        raise invalid_input(
            "role",
            "A role is either admin or member; ownership moves only by creating a workspace.",
            status_code=400,
        )

    target = _membership(db, session, member_id)
    _refuse_the_owner(target, "demoted")

    scoped_update(db, session, "memberships", member_id, {"role": role})
    return {"memberId": member_id, "role": role}


@router.delete("/{workspace_id}/members/{member_id}", status_code=204)
def remove_member(
    workspace_id: str,
    member_id: str,
    request: Request,
    db: Any = Depends(get_database),
) -> None:
    """Remove a member. Owner or admin; the owner cannot be removed."""
    # `/members/me` is declared after `/{member_id}`, so FastAPI routes "me" here
    # first. Delegating is cheaper and clearer than reordering the decorators.
    if member_id == "me":
        return leave_workspace(workspace_id, request, db)

    session = resolve_session(request, db)
    assert_role(session, ("owner", "admin"), "remove a member")
    if workspace_id != session.workspace_id:
        raise not_found("That workspace does not exist in this session.")

    target = _membership(db, session, member_id)
    _refuse_the_owner(target, "removed")

    (
        scope(db, session, "memberships")
        .delete()
        .eq("id", member_id)
        .execute()
    )


@router.delete("/{workspace_id}/members/me", status_code=204)
def leave_workspace(
    workspace_id: str,
    request: Request,
    db: Any = Depends(get_database),
) -> None:
    """Leave a workspace. The owner cannot leave one they alone would strand."""
    session = resolve_session(request, db)
    if workspace_id != session.workspace_id:
        raise not_found("That workspace does not exist in this session.")

    mine = [
        row
        for row in (scope(db, session, "memberships").execute().data or [])
        if str(row.get("user_id")) == str(session.user_id)
    ]
    if not mine:
        raise not_found("You are not a member of this workspace.")
    _refuse_the_owner(mine[0], "left")

    (scope(db, session, "memberships").delete().eq("id", mine[0]["id"]).execute())
