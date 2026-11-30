"""The records CSV: a ceiling first, then eight columns a page at a time (FR7.1).

Two numbers bound this file, and they protect different things (NFR-SC1, NFR-SC2):

- `EXPORT_MAX_RECORDS` (50,000) is the *ceiling*. Past it the API refuses with `413`
  before a byte of CSV is written, because a file the browser has already started
  receiving is a file it will trust, and a truncated one looks whole.
- `EXPORT_PAGE_ROWS` (200) is the *memory*. The export never holds the file: it writes
  a header, then reads 200 records at a time in primary-key order, looks up their
  analysis for one pinned run, and yields lines. Resident cost does not move with the
  workspace's size.

The order is `id ASC` and not the submission date on purpose: `submitted_at` is
nullable on this table and Postgres sorts NULLs first in a DESC order, so a cursor
taken from a date-less row becomes NULL, the next page matches nothing, and an empty
page is this loop's clean end — a silently truncated file. `id` is the primary key:
unique by construction, so paging cannot lose or repeat a row.

The loop ends on an **empty** page, never a short one: a project-level PostgREST row
cap would otherwise truncate the file at exactly the point it looked finished.
"""

import csv
import io
import logging
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, Iterator, List, Optional

from app.config import settings
from app.core.csv_safety import neutralise_for_export
from app.core.errors import AppError, too_large
from app.core.logfields import at_now
from app.core.scope import scope
from app.core.session import Session
from app.services import dashboard

logger = logging.getLogger(__name__)

COLUMNS = (
    "id",
    "text",
    "submitted_at",
    "rating",
    "customer_name",
    "source",
    "category",
    "sentiment",
)
BOM = "\ufeff"


def filename_for(slug: Optional[str], today: Optional[datetime] = None) -> str:
    """`<slug>-records-<YYYY-MM-DD>.csv`, restricted to `[a-z0-9-]` (NFR-S8).

    The slug arrives already validated — `_slug_for` restricts it when a workspace is
    created — but this function does not rely on that: a row written by hand, a
    migration or a future import can put a quote or a carriage return in the column,
    and that is how a download becomes response splitting. Stripping here makes the
    header safe by construction rather than by a promise made somewhere else.
    """
    stamp = (today or datetime.now(timezone.utc)).strftime("%Y-%m-%d")
    safe = re.sub(r"[^a-z0-9-]", "", (slug or "workspace").strip().lower()) or "workspace"
    return f"{safe}-records-{stamp}.csv"


def _page_size() -> int:
    """Read the setting at call time, so a test or a deployment can change it."""
    return max(1, int(settings.EXPORT_PAGE_ROWS))


def count_records(db: Any, session: Session) -> int:
    """The workspace's record count, read as a count and never as rows (NFR-SC3).

    `count="exact"` asks PostgREST for the total in `Content-Range`; `limit(1)` keeps
    the body to one id, which the caller ignores. A read that fetched rows to count
    them would pay the workspace's whole text size to decide it cannot afford it.
    """
    result = (
        scope(db, session, "feedback_records", "id", count="exact")
        .limit(1)
        .execute()
    )
    total = getattr(result, "count", None)
    if total is None:
        # A guard whose measurement is unavailable is a guard that has been removed.
        # No count means no ceiling, and no ceiling means no export.
        raise AppError(
            503,
            "database_unavailable",
            "The export could not be prepared. Try again.",
            field="records",
        )
    return int(total)


def refuse_if_too_large(total: int, limit: int) -> None:
    """Raise `413 export_too_large` past the ceiling, naming both numbers (NFR-SC1)."""
    if total <= limit:
        return
    raise too_large(
        f"This workspace holds {total:,} records and one export is limited to "
        f"{limit:,}. Export is not available at this size yet.",
        field="records",
    )


def _rows(db: Any, session: Session, after: Optional[str]) -> List[Dict[str, Any]]:
    """One page of records, ordered by primary key."""
    query = scope(db, session, "feedback_records")
    if after:
        query = query.gt("id", after)
    rows = query.order("id").limit(_page_size()).execute().data or []
    return rows


def _analysis_for(
    db: Any, session: Session, run_id: str, ids: List[str]
) -> Dict[str, Dict[str, Any]]:
    """This run's analysis for exactly these records, in one read."""
    if not ids:
        return {}
    rows = (
        scope(db, session, "analysis_results", "feedback_id,category,sentiment")
        .eq("run_id", run_id)
        .in_("feedback_id", ids)
        .execute()
        .data
        or []
    )
    return {str(row.get("feedback_id")): row for row in rows}


def stream_records(db: Any, session: Session) -> Iterator[str]:
    """Yield the CSV: BOM, header, then pages of rows. One page in memory at a time."""
    started = time.perf_counter()
    written = 0
    rows_written = 0

    def _log(outcome: str, **fields: Any) -> None:
        extra = " ".join(f"{key}={value}" for key, value in fields.items())
        logger.info(
            "[export] outcome=%s workspace=%s role=%s%s at=%s",
            outcome,
            session.workspace_id,
            session.role,
            f" {extra}" if extra else "",
            at_now(),
        )

    try:
        # Read once: a run finishing mid-export must not change half the file.
        run = dashboard.last_completed_run(db, session)
        run_id = str(run["id"]) if run else None

        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\r\n")
        writer.writerow(COLUMNS)
        header = BOM + buffer.getvalue()
        written += len(header.encode("utf-8"))
        yield header

        cursor: Optional[str] = None
        while True:
            page = _rows(db, session, cursor)
            if not page:
                break
            analysis = (
                _analysis_for(db, session, run_id, [str(row["id"]) for row in page])
                if run_id
                else {}
            )
            buffer = io.StringIO()
            writer = csv.writer(buffer, lineterminator="\r\n")
            for row in page:
                result = analysis.get(str(row["id"]), {})
                # Every string cell, not only the ones that need it today: `category`
                # is an unconstrained TEXT column, so the rule cannot enumerate its
                # own exceptions.
                writer.writerow(
                    [
                        neutralise_for_export(row.get("id")),
                        neutralise_for_export(row.get("text")),
                        neutralise_for_export(row.get("submitted_at")),
                        neutralise_for_export(row.get("rating")),
                        neutralise_for_export(row.get("customer_name")),
                        neutralise_for_export(row.get("source")),
                        neutralise_for_export(result.get("category")),
                        neutralise_for_export(result.get("sentiment")),
                    ]
                )
                rows_written += 1
            chunk = buffer.getvalue()
            written += len(chunk.encode("utf-8"))
            yield chunk
            cursor = str(page[-1]["id"])
    except Exception:  # noqa: BLE001 - every failure is logged, then re-raised
        # `reason=stream`: the browser saw a failed download, so the operator needs to
        # know the failure was mid-file rather than before the first byte.
        _log("failed", reason="stream", rows=rows_written)
        raise

    elapsed = int((time.perf_counter() - started) * 1000)
    _log("streamed", rows=rows_written, bytes=written, ms=elapsed)
