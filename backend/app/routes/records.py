"""The records CSV route (C7, FR7.1, BR10.6).

Owner or admin only, and the ceiling is checked **before** the response starts: a
refusal that arrives after the browser has received a header row is a refusal the
browser will never show. A member is refused before a byte is written for the same
reason.

The filename is composed from `session.workspace_slug`, which `_slug_for` restricted
to `[a-z0-9-]` when the workspace was created. Building it from a fresh read of the
row would be a second source of the same string, and a workspace name that contains
`"` or a carriage return is how a download becomes response splitting (NFR-S8).
"""

import logging
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from app.core.errors import AppError
from app.core.logfields import at_now
from app.core.session import assert_role, resolve_session
from app.config import settings
from app.database import get_database
from app.services import records_export

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/records", tags=["Records"])


def _log(outcome: str, session: Any, **fields: Any) -> None:
    """One line per export outcome, in the fixed field vocabulary (NFR-O1, NFR-O4)."""
    extra = " ".join(f"{key}={value}" for key, value in fields.items())
    logger.info(
        "[export] outcome=%s workspace=%s role=%s%s at=%s",
        outcome,
        session.workspace_id,
        session.role,
        f" {extra}" if extra else "",
        at_now(),
    )


@router.get("/export")
def export_records(
    request: Request,
    db: Any = Depends(get_database),
) -> StreamingResponse:
    """Stream every record in the workspace with its analysis, as CSV."""
    session = resolve_session(request, db)

    try:
        assert_role(session, ("owner", "admin"), "export the records")
    except AppError:
        _log("denied", session)
        raise

    try:
        total = records_export.count_records(db, session)
    except AppError:
        # reason=count: the refusal happened before the first byte, so the browser
        # saw an error rather than a failed download.
        _log("failed", session, reason="count")
        raise

    limit = int(settings.EXPORT_MAX_RECORDS)
    try:
        records_export.refuse_if_too_large(total, limit)
    except AppError:
        _log("refused", session, records=total, limit=limit, reason="too_large")
        raise

    return StreamingResponse(
        records_export.stream_records(db, session),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{records_export.filename_for(session.workspace_slug)}"'
            ),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
