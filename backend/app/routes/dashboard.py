"""The dashboard route: both views, three figures, recommendations and trends (WF3).

The response carries the ``runId`` it reflects, so a surface can tell the person
which run they are looking at and refresh when a newer one completes.
"""

from typing import Any, Dict

from fastapi import APIRouter, Depends, Request

from app.config import settings
from app.core.session import resolve_session
from app.database import get_database
from app.services.dashboard import build_dashboard

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("")
def get_dashboard(request: Request, db: Any = Depends(get_database)) -> Dict[str, Any]:
    """Serve the dashboard pinned to the last completed run (BR5.8)."""
    session = resolve_session(request, db)
    return build_dashboard(db, session, settings)
