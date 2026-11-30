"""The feedback routes: start a run, stream it, page the records (C1, WF2, WF4).

Run analysis answers 202 at once and the client opens one progress stream. The
stream pushes each change as soon as the run row changes, so the panel moves with
the work instead of refreshing on a timer; a client that cannot stream falls back
to polling the same payload. A second press while a run is live is refused with
409; a member is refused with 403. The analysis set is every record without a
result for the current run, so a crashed import is never left unanalysed (BR2.6).
"""

import json
import time
from typing import Any, Callable, Dict, Iterator, List

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from fastapi.responses import StreamingResponse

from app.config import settings
from app.core.errors import AppError, invalid_input
from app.core.session import assert_role, resolve_session
from app.database import get_database
from app.services import dashboard as dashboard_service
from app.services import intake
from app.services import runs
from app.services.analysis import get_provider_factory

router = APIRouter(prefix="/feedback", tags=["Feedback"])

# How often the stream asks the database whether the run changed. The run writes
# per record and per file, so half a second is the resolution the panel needs
# without a query per millisecond.
PROGRESS_INTERVAL_SECONDS = 0.4
# A stream never outlives the stall window twice over: a run that far past its
# last heartbeat is failed by the read, so the stream ends with that verdict.
PROGRESS_MAX_SECONDS = 30 * 60
PROGRESS_KEEPALIVE_SECONDS = 15.0


def _event(name: str, payload: Any) -> str:
    """One server-sent event frame."""
    return f"event: {name}\ndata: {json.dumps(payload, default=str)}\n\n"


def _progress_events(db: Any, session: Any, run_id: str) -> Iterator[str]:
    """Yield the run's progress, one frame per change, ending on a terminal state."""
    deadline = time.monotonic() + PROGRESS_MAX_SECONDS
    last_frame: str | None = None
    last_sent = time.monotonic()

    while time.monotonic() < deadline:
        try:
            payload = runs.read_run(db, session, run_id, settings)
        except AppError as exc:
            # The run vanished or moved workspace mid-stream: say so and stop,
            # rather than holding the connection open on a run that is gone.
            yield _event("error", {"message": getattr(exc, "message", str(exc))})
            return

        frame = json.dumps(payload, sort_keys=True, default=str)
        if frame != last_frame:
            last_frame = frame
            last_sent = time.monotonic()
            yield _event("progress", payload)
            if payload.get("state") in runs.TERMINAL_STATES:
                return
        elif time.monotonic() - last_sent >= PROGRESS_KEEPALIVE_SECONDS:
            # A quiet run is still a live one; a comment keeps proxies from
            # closing the connection while the provider thinks.
            last_sent = time.monotonic()
            yield ": keep-alive\n\n"

        time.sleep(PROGRESS_INTERVAL_SECONDS)

    yield _event(
        "error",
        {"message": "The progress stream closed before the run finished. Reload to see the result."},
    )


@router.post("/run", status_code=202)
async def start_analysis_run(
    request: Request,
    files: List[UploadFile] = File(default=[]),
    db: Any = Depends(get_database),
    provider_factory: Callable[[], Any] = Depends(get_provider_factory),
    scheduler: Callable[[Callable[[], None]], None] = Depends(runs.get_run_scheduler),
) -> Dict[str, Any]:
    """Accept a set of CSV files and start one run for the session's workspace."""
    session = resolve_session(request, db)
    assert_role(session, ("owner", "admin"), "run analysis")

    uploads = []
    for upload in files:
        content = await upload.read()
        uploads.append((upload.filename or "unnamed.csv", content))

    if not uploads:
        # BR1.6: an empty selection says so in words the person can act on,
        # rather than surfacing a framework validation error.
        raise invalid_input("files", "Choose a folder that contains CSV files.")

    # A phone cannot open a folder picker, so a zip is accepted and unpacked here.
    uploads, archive_error = intake.expand_archives(
        uploads,
        max_member_bytes=settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024,
        max_total_bytes=settings.MAX_TOTAL_UPLOAD_SIZE_MB * 1024 * 1024,
    )
    if archive_error:
        raise invalid_input("files", archive_error)
    if not uploads:
        raise invalid_input("files", "That archive contains no .csv file, so there is nothing to analyse.")

    return runs.start_run(db, session, uploads, provider_factory, scheduler, settings)


@router.get("/runs/{run_id}")
def get_run_status(
    run_id: str,
    request: Request,
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Return the run's state, per-file results, counts and cause (poll fallback)."""
    session = resolve_session(request, db)
    return runs.read_run(db, session, run_id, settings)


@router.get("/runs/{run_id}/stream")
def stream_run_status(
    run_id: str,
    request: Request,
    db: Any = Depends(get_database),
) -> StreamingResponse:
    """Stream the run's progress as server-sent events until it ends.

    Opened with the same bearer token and workspace header as every other call,
    which is why the client reads it with ``fetch`` rather than ``EventSource``:
    a browser's EventSource cannot send an Authorization header.
    """
    session = resolve_session(request, db)
    # Fail fast on an unknown run: a 404 here is a bug in the client's run id,
    # and an empty stream would hide it until the connection timed out.
    runs.read_run(db, session, run_id, settings)

    return StreamingResponse(
        _progress_events(db, session, run_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("")
def list_feedback(
    request: Request,
    page: int = Query(1, ge=1),
    size: int = Query(settings.FEEDBACK_PAGE_SIZE_DEFAULT, ge=1, le=200),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Page the workspace's records with the latest run's analysis attached."""
    session = resolve_session(request, db)
    return dashboard_service.record_page(db, session, page=page, size=size)
