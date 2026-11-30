"""Session resolution and role enforcement (BR7.1, BR7.2, BR7.6).

``resolve_session`` is the only place a bearer token is read. A session names
exactly one workspace: the ``X-Workspace-Id`` header when it is present,
otherwise the single membership the caller has. A header naming a workspace the
caller does not belong to is refused with 403, because the token is valid and
only the workspace choice is wrong.
"""

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Sequence

from app.core.errors import forbidden, unauthenticated
from app.database import get_token_user

WORKSPACE_HEADER = "X-Workspace-Id"
ROLES: Sequence[str] = ("owner", "admin", "member")
ROLE_RANK: Dict[str, int] = {"member": 1, "admin": 2, "owner": 3}


@dataclass(frozen=True)
class Session:
    """The resolved caller: who they are, which workspace, and their role in it."""

    user_id: str
    email: str
    workspace_id: str
    workspace_slug: str
    workspace_name: str
    role: str


def _bearer_token(request: Any) -> str:
    header = request.headers.get("authorization") or request.headers.get("Authorization") or ""
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return ""
    return token.strip()


def memberships_for_user(db: Any, user_id: str) -> List[Dict[str, Any]]:
    """Return every membership the user holds, with the workspace it names.

    This is the identity bootstrap, and the one read that necessarily happens
    before a workspace is known; every workspace-scoped read after it goes
    through ``core.scope``. It is also what ``GET /workspaces`` renders, so a
    route never composes a filter of its own.
    """
    rows = db.table("memberships").select("*").eq("user_id", user_id).execute().data or []
    if not rows:
        return []
    workspace_ids = [row["workspace_id"] for row in rows]
    workspaces = (
        db.table("workspaces")
        .select("id,name,slug,description,created_at")
        .in_("id", workspace_ids)
        .execute()
        .data
        or []
    )
    by_id = {workspace["id"]: workspace for workspace in workspaces}
    resolved: List[Dict[str, Any]] = []
    for row in rows:
        workspace = by_id.get(row["workspace_id"])
        if workspace is None:
            continue
        resolved.append(
            {
                "workspace_id": workspace["id"],
                "workspace_name": workspace.get("name", ""),
                "workspace_slug": workspace.get("slug", ""),
                "workspace_description": workspace.get("description"),
                "workspace_created_at": workspace.get("created_at"),
                "role": row.get("role", "member"),
            }
        )
    return resolved


def resolve_user(request: Any, db: Any) -> Dict[str, str]:
    """Resolve the bearer token to ``{"id", "email"}`` or raise 401.

    Kept separate from :func:`resolve_session` because creating the first
    workspace happens before the caller belongs to one.
    """
    if db is None:
        raise unauthenticated("The database is not configured, so no session can be resolved.")

    token = _bearer_token(request)
    if not token:
        raise unauthenticated("This route requires a bearer token.")

    user = get_token_user(db, token)
    if user is None:
        raise unauthenticated("The session token is invalid or expired.")
    return user


def resolve_session(request: Any, db: Any) -> Session:
    """Resolve the request's session or raise a 401/403 ``AppError``."""
    user = resolve_user(request, db)

    memberships = memberships_for_user(db, user["id"])
    if not memberships:
        raise forbidden(
            "This account does not belong to a workspace yet. Create one first.",
            action="create_workspace",
        )

    requested = request.headers.get(WORKSPACE_HEADER) or request.headers.get(WORKSPACE_HEADER.lower())
    if requested:
        chosen = next(
            (item for item in memberships if item["workspace_id"] == requested),
            None,
        )
        if chosen is None:
            raise forbidden("This account is not a member of that workspace.", action="select_workspace")
    elif len(memberships) == 1:
        chosen = memberships[0]
    else:
        raise forbidden(
            "This account belongs to more than one workspace; name one with the X-Workspace-Id header.",
            action="select_workspace",
        )

    role = chosen["role"] if chosen["role"] in ROLES else "member"
    return Session(
        user_id=user["id"],
        email=user["email"],
        workspace_id=chosen["workspace_id"],
        workspace_slug=chosen["workspace_slug"],
        workspace_name=chosen["workspace_name"],
        role=role,
    )


def assert_role(session: Session, allowed: Iterable[str], action: str) -> None:
    """Raise a 403 unless the session's role is in ``allowed``.

    The UI also hides the control; this check is the enforcement (BR7.2).
    """
    allowed_roles = tuple(allowed)
    if session.role in allowed_roles:
        return
    required = " or ".join(allowed_roles)
    raise forbidden(
        f"Your role ({session.role}) may not {action}. This action needs {required}.",
        action=action,
    )
