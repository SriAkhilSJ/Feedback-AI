"""Session-resolved identity (BR7.1, BR7.6).

Credentials are held by Supabase Auth; the SPA signs in directly and sends the
resulting token. The API's job is to say who that token belongs to and which
workspace it is acting in — nothing here receives or stores a password.
"""

from typing import Any, Dict

from fastapi import APIRouter, Depends, Request

from app.core.session import memberships_for_user, resolve_session
from app.database import get_database

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/me")
def get_current_user(request: Request, db: Any = Depends(get_database)) -> Dict[str, Any]:
    """Return the caller, the workspace the session resolved, and their memberships."""
    session = resolve_session(request, db)
    memberships = memberships_for_user(db, session.user_id)

    return {
        "user": {"id": session.user_id, "email": session.email},
        "workspace": {
            "id": session.workspace_id,
            "name": session.workspace_name,
            "slug": session.workspace_slug,
            "role": session.role,
        },
        "memberships": [
            {
                "workspaceId": item["workspace_id"],
                "name": item["workspace_name"],
                "slug": item["workspace_slug"],
                "role": item["role"],
            }
            for item in memberships
        ],
    }
