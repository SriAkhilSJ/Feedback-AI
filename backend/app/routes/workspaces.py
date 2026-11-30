"""Workspaces: list, create and delete (BR7.3, BR7.7, C6).

Creating a workspace writes an owner membership for the caller in the same
transaction as the workspace row (BR7.7) — see ``services/workspaces.py`` — so a
workspace always has exactly one owner. Deleting one is a single row delete:
every dependent row goes with it through ``ON DELETE CASCADE``, which is the
whole deletion handler (C6).
"""

import re
import uuid
import logging
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from app.config import settings
from app.core.errors import AppError, database_unavailable, invalid_input, not_found
from app.core.logfields import at_now
from app.core.session import assert_role, memberships_for_user, resolve_session, resolve_user
from app.database import get_database
from app.services.workspaces import create_workspace_with_owner, workspace_for_session

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])

logger = logging.getLogger(__name__)


def _log_delete(outcome: str, session: Any, **fields: Any) -> None:
    """One line per deletion outcome, in the fixed field vocabulary (NFR-O2, NFR-O4).

    After a deletion the row is gone, so this line is the only remaining evidence
    that it happened, who did it, and that the confirmation gate was passed rather
    than skipped.
    """
    extra = " ".join(f"{key}={value}" for key, value in fields.items())
    logger.info(
        "[delete] outcome=%s workspace=%s role=%s%s at=%s",
        outcome,
        session.workspace_id,
        session.role,
        f" {extra}" if extra else "",
        at_now(),
    )


class WorkspaceCreate(BaseModel):
    """The one field a workspace needs; the description is optional."""

    name: str = Field(..., min_length=1, max_length=120)
    description: str | None = None


def _slug_for(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    # 16 hex characters, not 6: the public feedback form uses this slug as the
    # only identifier on the product's one anonymous write, and 24 bits is
    # guessable (D2). Existing 6-hex slugs stay closed to the public door.
    return (base or "workspace")[:60] + "-" + uuid.uuid4().hex[:16]


@router.get("")
def list_workspaces(request: Request, db: Any = Depends(get_database)) -> List[Dict[str, Any]]:
    """List the workspaces the caller belongs to, with their role in each."""
    user = resolve_user(request, db)
    memberships = memberships_for_user(db, user["id"])

    return [
        {
            "id": membership["workspace_id"],
            "name": membership["workspace_name"],
            "slug": membership["workspace_slug"],
            "description": membership["workspace_description"],
            "created_at": membership["workspace_created_at"],
            "role": membership["role"],
        }
        for membership in sorted(memberships, key=lambda item: item["workspace_name"])
    ]


@router.post("", status_code=201)
def create_workspace(
    payload: WorkspaceCreate,
    request: Request,
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Create a workspace and make the caller its owner (BR7.7)."""
    user = resolve_user(request, db)

    name = " ".join(payload.name.split())
    if not name:
        raise invalid_input("name", "A workspace needs a name.")
    if len(name) > settings.MAX_WORKSPACE_NAME_CHARS:
        raise invalid_input(
            "name",
            f"A workspace name is at most {settings.MAX_WORKSPACE_NAME_CHARS} characters.",
        )

    workspace_id = f"ws-{uuid.uuid4().hex[:12]}"
    slug = _slug_for(name)
    # The bootstrap write: no session exists in a workspace yet, so this is the
    # one insert that cannot go through `scope`. Both rows land together.
    create_workspace_with_owner(
        db,
        {
            "id": workspace_id,
            "name": name,
            "slug": slug,
            "description": payload.description,
            "owner_user_id": user["id"],
        },
        {
            "id": f"mem-{uuid.uuid4().hex[:12]}",
            "workspace_id": workspace_id,
            "user_id": user["id"],
            "role": "owner",
        },
    )

    return {
        "id": workspace_id,
        "name": name,
        "slug": slug,
        "description": payload.description,
        "role": "owner",
    }


@router.delete("/{workspace_id}", status_code=204)
def delete_workspace(
    workspace_id: str,
    request: Request,
    confirm: str | None = None,
    db: Any = Depends(get_database),
) -> Response:
    """Delete a workspace and everything in it (owner only, confirmed by slug).

    The confirmation is a query parameter because a `DELETE` body is dropped by
    several proxies and by httpx's defaults; a confirmation that silently disappears
    turns "type the name to confirm" into "delete on one click".

    The order is the rule: role, then tenancy, then the row, then the confirmation,
    then the delete. A lookup that ran before the role check would let a stranger
    learn from the answer whether a workspace exists.
    """
    session = resolve_session(request, db)

    try:
        assert_role(session, ("owner",), "delete a workspace")
    except AppError:
        _log_delete("denied", session)
        raise

    # Tenancy before anything is loaded: a workspace row has no workspace_id column of
    # its own, so this comparison is the fence, and a foreign id must not be able to
    # make this route answer 400-versus-404 on another workspace's slug.
    if workspace_id != session.workspace_id:
        raise not_found("That workspace does not exist in this session.")

    workspace = workspace_for_session(db, session)
    if not workspace:
        _log_delete("absent", session)
        raise not_found("That workspace does not exist in this session.")
    if (confirm or "").strip() != str(workspace.get("slug") or ""):
        # `field: "confirmation"` and never the submitted value: the field is free
        # text, and a name pasted into it must not come back in a body or a log
        # (NFR-S10).
        _log_delete("refused", session, reason="confirmation")
        raise invalid_input(
            "confirmation",
            "Type the workspace name exactly to confirm.",
            status_code=400,
        )

    # The row's primary key is the workspace, so the delete is by id from here and
    # every child follows by ON DELETE CASCADE. The 404 comes from the pre-read above,
    # never from what this statement returns: a `DELETE` that matched no row has
    # already been answered, and a second 404 here would be a second source of truth
    # about whether the workspace existed.
    try:
        db.table("workspaces").delete().eq("id", workspace_id).execute()
    except Exception as error:  # noqa: BLE001 - the boundary is the database, not a type
        # NFR-RL2: a failed delete leaves the workspace as it was and says so. A `500`
        # would tell the caller their request was wrong; it was not — the store was.
        logger.error(
            "[delete] outcome=failed workspace=%s role=%s reason=%s at=%s",
            session.workspace_id,
            session.role,
            type(error).__name__,
            at_now(),
        )
        raise database_unavailable("The workspace could not be deleted. Try again.")
    _log_delete("deleted", session)
    return Response(status_code=204)
