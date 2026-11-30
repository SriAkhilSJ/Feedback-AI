"""Workspace creation: the two bootstrap writes, as one unit (BR7.7).

Creating a workspace writes the workspace row and the caller's owner membership,
and a failure between the two would leave a workspace nobody owns. PostgREST
offers no multi-statement transaction, so the pair is written by
``public.create_workspace_with_owner`` — a single function call that Postgres
runs atomically — whenever the client can make one. A client that cannot (the
test double) gets the compensating path: the membership failure deletes the
workspace row it already wrote, so no request can leave an ownerless workspace
behind.

This module owns the one write that happens before a session exists, which
``core/scope.py`` names as its single documented gap.
"""

import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)

CREATE_WORKSPACE_FUNCTION = "create_workspace_with_owner"


def workspace_for_session(db: Any, session: Any) -> Dict[str, Any]:
    """The caller's own workspace row (`id`, `slug`), or an empty dict.

    `workspaces` is keyed by its own id, so this is the one read in the product whose
    predicate is the primary key rather than a `workspace_id` column.
    """
    rows = (
        db.table("workspaces")
        .select("id,slug")
        .eq("id", session.workspace_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    return rows[0] if rows else {}


def create_workspace_with_owner(
    db: Any,
    workspace: Dict[str, Any],
    membership: Dict[str, Any],
) -> None:
    """Write a workspace and its owner membership together, or neither."""
    rpc = getattr(db, "rpc", None)
    if callable(rpc):
        rpc(
            CREATE_WORKSPACE_FUNCTION,
            {
                "p_workspace_id": workspace["id"],
                "p_name": workspace["name"],
                "p_slug": workspace["slug"],
                "p_description": workspace.get("description"),
                "p_owner_user_id": workspace["owner_user_id"],
                "p_membership_id": membership["id"],
            },
        ).execute()
        return

    db.table("workspaces").insert(workspace).execute()
    try:
        db.table("memberships").insert(membership).execute()
    except Exception:
        logger.warning(
            "Compensating: the owner membership for %s failed, so the workspace is removed.",
            workspace["id"],
        )
        db.table("workspaces").delete().eq("id", workspace["id"]).execute()
        raise
