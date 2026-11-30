"""`GET /api/reports/{format}`: the six-section PDF and the report CSV (C4, FR6.1).

Two formats, one fact list. The PDF is composed entirely before the response starts,
so a failure is a clean `500` with no bytes sent; the CSV streams, so its only
mid-flight failure closes the stream and is logged rather than hidden (NFR12.19).

A metadata read that fails does **not** fail the document: the section prints `n/a`
and the download still happens (NFR12.22). Only the dashboard read is fatal, because
without it there is no report at all.
"""

import logging
import re
import time
from typing import Any, Dict, Literal, Optional, Tuple

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import StreamingResponse

from app.config import settings
from app.core.errors import AppError, database_unavailable
from app.core.logfields import at_now
from app.core.scope import scope
from app.core.session import assert_role, resolve_session
from app.database import get_database
from app.services import dashboard as dashboard_service
from app.services.reports import compose as composer
from app.services.reports import render_csv, render_pdf

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/reports", tags=["Reports"])


def _log(outcome: str, session: Any, **fields: Any) -> None:
    extra = " ".join(f"{key}={value}" for key, value in fields.items() if value is not None)
    logger.info(
        "[report] outcome=%s workspace=%s%s at=%s",
        outcome,
        getattr(session, "workspace_id", "-"),
        f" {extra}" if extra else "",
        at_now(),
    )


def filename_for(slug: str, run_id: str, fmt: str, today: str) -> str:
    """`<slug>-report-<run8>-<YYYY-MM-DD>.<ext>` with both parts sanitised (NFR12.12)."""
    safe_slug = re.sub(r"[^a-z0-9-]", "", (slug or "workspace").strip().lower()) or "workspace"
    digits = "".join(ch for ch in run_id if ch in "0123456789abcdefABCDEF") or "00000000"
    return f"{safe_slug}-report-{digits[:8].lower()}-{today}.{fmt}"


def _metadata(db: Any, session: Any) -> Tuple[Optional[int], Optional[str], Optional[str], bool]:
    """The record count and the submission-date range, never by fetching the rows.

    A select of `feedback_records` with no `count` and no `limit` is bounded by the
    project's PostgREST row cap, which is how a report ends up disagreeing with the
    records export about the same workspace (NFR12.3, NFR12.28).
    """
    ok = True
    count: Optional[int] = None
    earliest: Optional[str] = None
    latest: Optional[str] = None
    try:
        result = scope(db, session, "feedback_records", "id", count="exact").limit(1).execute()
        raw = getattr(result, "count", None)
        count = int(raw) if raw is not None else None
        if count is None:
            ok = False
    except Exception:  # noqa: BLE001 - a metadata read never fails the document
        ok = False

    for name, descending in (("earliest", False), ("latest", True)):
        try:
            rows = (
                scope(db, session, "feedback_records", "submitted_at")
                .is_("submitted_at", "not.null")
                .order("submitted_at", desc=descending)
                .limit(1)
                .execute()
                .data
                or []
            )
            if rows:
                value = rows[0].get("submitted_at")
                if name == "earliest":
                    earliest = value
                else:
                    latest = value
        except Exception:  # noqa: BLE001 - same posture as the count
            ok = False

    return count, earliest, latest, ok


@router.get("/{format}")
def download_report(
    format: Literal["pdf", "csv"],
    request: Request,
    db: Any = Depends(get_database),
) -> Response:
    """Serve the report the last completed run produced, as PDF or CSV."""
    started = time.perf_counter()
    session = None
    try:
        session = resolve_session(request, db)
        assert_role(session, ("owner", "admin", "member"), "read reports")
    except AppError:
        _log("denied", session, format=format)
        raise

    try:
        payload = dashboard_service.build_dashboard(db, session, settings)
    except AppError:
        raise
    except Exception:  # noqa: BLE001 - the fatal read, classified as a store problem
        _log("failed", session, format=format, reason="database")
        raise database_unavailable("The report could not be prepared. Try again.")

    if payload.get("runId") is None:
        _log("refused", session, format=format, reason="no_run")
        from app.core.errors import conflict

        raise conflict(
            "This workspace has no completed analysis yet. Run analysis, then download the report."
        )

    record_count, date_from, date_to, metadata_ok = _metadata(db, session)
    if not metadata_ok:
        _log("degraded", session, format=format, reason="count")

    stories = composer.compose(
        payload,
        session,
        threshold=int(settings.THEME_MIN_MENTIONS),
        record_count=record_count,
        date_from=date_from,
        date_to=date_to,
    )
    window = f"run {stories.run_id}"
    if payload.get("startedAt"):
        window += f" · started {payload['startedAt']}"
    if payload.get("finishedAt"):
        window += f" · finished {payload['finishedAt']}"

    name = filename_for(
        session.workspace_slug, stories.run_id, format, composer.today_stamp()
    )
    headers = {
        "Content-Disposition": f'attachment; filename="{name}"',
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
    }

    if format == "pdf":
        try:
            body = render_pdf.render(stories, subtitle_run_window=window)
        except Exception as exc:  # noqa: BLE001 - a broken report is never a short one
            _log("failed", session, format=format, reason=type(exc).__name__)
            from app.core.errors import AppError as _AppError

            raise _AppError(
                500,
                "report_render_failed",
                "The report could not be built. Try again.",
            )
        elapsed = int((time.perf_counter() - started) * 1000)
        _log(
            "rendered",
            session,
            format=format,
            run=stories.run_id,
            facts=stories.fact_count,
            bytes=len(body),
            ms=elapsed,
        )
        return Response(
            content=body,
            media_type="application/pdf",
            headers=headers,
        )

    def stream():
        written = 0
        try:
            for chunk in render_csv.render(stories):
                written += len(chunk.encode("utf-8"))
                yield chunk
        except Exception:  # noqa: BLE001 - the status is already 200
            _log("failed", session, format=format, reason="stream")
            raise
        elapsed = int((time.perf_counter() - started) * 1000)
        _log(
            "rendered",
            session,
            format=format,
            run=stories.run_id,
            facts=stories.fact_count,
            bytes=written,
            ms=elapsed,
        )

    return StreamingResponse(
        stream(),
        media_type="text/csv; charset=utf-8",
        headers=headers,
    )
