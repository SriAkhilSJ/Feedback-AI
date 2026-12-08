"""Runs: start, background execution, heartbeat, stall clearing, terminal states.

A run is the unit the poller watches. It starts ``queued``, moves to ``reading``
while files are parsed, to ``analysing`` while records are classified, and ends
in exactly one terminal state (BR1.7, BR1.8, BR1.9, BR1.12, BR2.5).

The run executes in a background thread and writes a heartbeat after each file
and after each analysed record as well as after each batch, because one record
can take a full read timeout plus a retry — a single slow batch must never look
like a dead run. A run whose heartbeat is older than the stall window is marked
``failed`` with cause ``stalled`` — by the next press and by every poll — so a
crash never leaves the workspace locked out.

Two things keep a stalled judgement from fighting a live worker. Every write the
worker makes is conditional on the run still being non-terminal, so a poll that
marked the run ``failed`` is never overwritten by a later ``completed``; and a
start request is refused while a worker thread is still alive for that
workspace, even if the row it watches has already been marked terminal.
"""

import hashlib
import logging
import threading
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from app.config import Settings, settings as default_settings
from app.core.errors import AppError, conflict, invalid_input, not_found
from app.core.failures import ProviderConfigError, ProviderError, ProviderPayloadError
from app.core.redaction import redact
from app.core.scope import (
    scope,
    scoped_delete_where,
    scoped_insert,
    scoped_insert_many,
    scoped_update_where,
    scoped_upsert,
)
from app.core.session import Session, assert_role
from app.services import intake, themes
from app.services.analysis import ANALYSIS_VERSION, AnalysisProvider, analyse_record

logger = logging.getLogger(__name__)

TERMINAL_STATES = frozenset({"completed", "completed_no_usable_records", "failed"})
ACTIVE_STATES: Tuple[str, ...] = ("queued", "reading", "analysing")

STALL_CAUSE = "stalled"
PROVIDER_CAUSE = "analysis service did not respond"

# Which workspace has a worker thread alive in this process. The database row is
# the record of a run; this map only closes the window in which a poll has
# already marked that row terminal while its thread is still working, which the
# row alone cannot express. It is never the store of record.
_live_workers: Dict[str, str] = {}
_live_workers_lock = threading.Lock()


class RunNoLongerActive(Exception):
    """Raised inside a worker when the run reached a terminal state elsewhere."""

    def __init__(self, run_id: str) -> None:
        super().__init__(f"Run {run_id} is no longer active.")
        self.run_id = run_id


def live_run_for(workspace_id: str) -> Optional[str]:
    """The run id whose worker thread is alive in this process, if any."""
    with _live_workers_lock:
        return _live_workers.get(workspace_id)


def reset_live_workers() -> None:
    """Forget every registered worker. Used to isolate tests, never by a route."""
    with _live_workers_lock:
        _live_workers.clear()


def _claim_worker(workspace_id: str, run_id: str) -> Optional[str]:
    """Register a worker, or return the run id already holding the workspace."""
    with _live_workers_lock:
        existing = _live_workers.get(workspace_id)
        if existing is not None:
            return existing
        _live_workers[workspace_id] = run_id
        return None


def _release_worker(workspace_id: str, run_id: str) -> None:
    with _live_workers_lock:
        if _live_workers.get(workspace_id) == run_id:
            _live_workers.pop(workspace_id, None)



def now_utc() -> datetime:
    """The current time, always aware and always UTC."""
    return datetime.now(timezone.utc)


def to_iso(value: Optional[datetime]) -> str:
    """Serialise a datetime for storage and comparison."""
    return (value or now_utc()).isoformat()


def parse_iso(value: Any) -> Optional[datetime]:
    """Read a stored timestamp, tolerating a trailing ``Z`` and naive values."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def new_run_id() -> str:
    """A fresh run identifier."""
    return f"run-{uuid.uuid4().hex[:12]}"


def _next_started_at(db: Any, session: Session) -> datetime:
    """A start time strictly after every run already recorded in this workspace.

    The platform clock ticks in steps of roughly 15 ms, so two runs created inside
    one tick can carry a microsecond-identical ``started_at``. Run order is read
    from that column — the predecessor a trend compares against, the last
    completed run the dashboard serves — so a tie makes the second run's
    predecessor invisible and the comparison reports nothing (BR5.5). One
    microsecond past the newest stored start keeps the order unambiguous and the
    time still the moment the run began.
    """
    started = now_utc()
    newest = (
        scope(db, session, "import_runs", "started_at")
        .order("started_at", desc=True)
        .limit(1)
        .execute()
        .data
        or []
    )
    latest = parse_iso(newest[0].get("started_at")) if newest else None
    if latest is not None and started <= latest:
        started = latest + timedelta(microseconds=1)
    return started


def schedule_in_background(work: Callable[[], None]) -> None:
    """Run ``work`` on a daemon thread so the 202 returns at once."""
    thread = threading.Thread(target=work, name="feedback-import-run", daemon=True)
    thread.start()


def get_run_scheduler() -> Callable[[Callable[[], None]], None]:
    """FastAPI dependency returning the scheduler a start request uses."""
    return schedule_in_background


def _counts(run: Dict[str, Any]) -> Dict[str, int]:
    return {
        "filesRead": int(run.get("files_read") or 0),
        "filesTotal": int(run.get("files_total") or 0),
        "rowsImported": int(run.get("rows_imported") or 0),
        "rowsSkipped": int(run.get("rows_skipped") or 0),
        "duplicatesSkipped": int(run.get("duplicates_skipped") or 0),
        "rowsTotal": int(run.get("rows_total") or 0),
        "rowsAnalysed": int(run.get("rows_analysed") or 0),
    }


def load_run(db: Any, session: Session, run_id: str) -> Optional[Dict[str, Any]]:
    """Read one run inside the session's workspace, or None."""
    rows = (
        scope(db, session, "import_runs")
        .eq("id", run_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    return rows[0] if rows else None


def find_active_run(db: Any, session: Session) -> Optional[Dict[str, Any]]:
    """The workspace's non-terminal run, if there is one (BR1.8)."""
    rows = scope(db, session, "import_runs").in_("state", list(ACTIVE_STATES)).execute().data or []
    if not rows:
        return None
    return sorted(rows, key=lambda row: str(row.get("started_at") or ""), reverse=True)[0]


def _is_stalled(run: Dict[str, Any], stall_minutes: int) -> bool:
    heartbeat = parse_iso(run.get("heartbeat_at")) or parse_iso(run.get("started_at"))
    if heartbeat is None:
        return True
    return now_utc() - heartbeat > timedelta(minutes=stall_minutes)


def _fail_run(db: Any, session: Session, run_id: str, cause: str) -> bool:
    """Mark a non-terminal run failed; a terminal run is never overwritten."""
    updated = scoped_update_where(
        db,
        session,
        "import_runs",
        run_id,
        {
            "state": "failed",
            "error_cause": cause,
            "finished_at": to_iso(now_utc()),
            "heartbeat_at": to_iso(now_utc()),
        },
        any_of={"state": list(ACTIVE_STATES)},
    )
    return bool(updated)


def clear_stalled(db: Any, session: Session, config: Settings | None = None) -> int:
    """Mark any non-terminal run with an old heartbeat as failed (BR1.9).

    Run on every poll and before every new run, so a crash mid-run clears
    itself without anyone pressing Run analysis.
    """
    active = config or default_settings
    cleared = 0
    for run in scope(db, session, "import_runs").in_("state", list(ACTIVE_STATES)).execute().data or []:
        if _is_stalled(run, active.RUN_STALL_MINUTES):
            if _fail_run(db, session, run["id"], STALL_CAUSE):
                cleared += 1
                logger.warning("Run %s had no progress for %s minutes; marked failed.", run["id"], active.RUN_STALL_MINUTES)
    return cleared


def start_run(
    db: Any,
    session: Session,
    uploads: Sequence[Tuple[str, bytes]],
    provider_factory: Callable[[], AnalysisProvider],
    scheduler: Callable[[Callable[[], None]], None],
    config: Settings | None = None,
) -> Dict[str, Any]:
    """Accept a run: 202 with the run id, or a refusal the caller can branch on."""
    active = config or default_settings
    assert_role(session, ("owner", "admin"), "run analysis")

    clear_stalled(db, session, active)

    if find_active_run(db, session) is not None:
        raise conflict("A run is already in progress for this workspace. Wait for it to finish.")
    if live_run_for(session.workspace_id) is not None:
        # The row may already read as terminal because a poll cleared a stall,
        # but the thread that owns it is still working. Starting a second run
        # would put two workers on one workspace.
        raise conflict("A run is already in progress for this workspace. Wait for it to finish.")

    folder = intake.describe_folder(uploads)
    if folder["state"] != "ready":
        raise invalid_input("files", str(folder["message"]))

    oversized = [name for name, content in uploads if len(content) > active.MAX_UPLOAD_SIZE_MB * 1024 * 1024]
    if oversized:
        raise invalid_input(
            "files",
            f"These files exceed the {active.MAX_UPLOAD_SIZE_MB} MB limit: {', '.join(sorted(oversized))}.",
        )

    total_bytes = sum(len(content) for _, content in uploads)
    if total_bytes > active.MAX_TOTAL_UPLOAD_SIZE_MB * 1024 * 1024:
        # The per-file ceiling alone lets a hundred small files through; the
        # aggregate ceiling is what bounds one run's memory and parse time.
        raise invalid_input(
            "files",
            f"These files total {total_bytes / (1024 * 1024):.1f} MB; one run may read at most "
            f"{active.MAX_TOTAL_UPLOAD_SIZE_MB} MB.",
        )

    try:
        provider = provider_factory()
    except ProviderConfigError as exc:
        raise AppError(
            422,
            "provider_unavailable",
            str(exc),
            field=exc.setting,
        ) from exc

    started = _next_started_at(db, session)
    run_id = new_run_id()
    workspace_id = session.workspace_id

    claimed_by = _claim_worker(workspace_id, run_id)
    if claimed_by is not None:
        raise conflict("A run is already in progress for this workspace. Wait for it to finish.")

    try:
        scoped_insert(
            db,
            session,
            "import_runs",
            {
                "id": run_id,
                "state": "queued",
                "started_at": to_iso(started),
                "heartbeat_at": to_iso(started),
                "finished_at": None,
                "files_read": 0,
                "rows_imported": 0,
                "rows_skipped": 0,
                "duplicates_skipped": 0,
                "error_cause": None,
                "created_by": session.user_id,
            },
        )
    except Exception:
        _release_worker(workspace_id, run_id)
        raise

    files = list(uploads)

    def _work() -> None:
        try:
            execute_run(db, session, run_id, files, provider, active)
        finally:
            _release_worker(workspace_id, run_id)

    try:
        scheduler(_work)
    except Exception:
        # The row exists but no thread will ever run it. Left as `queued` it
        # holds the workspace until the stall window clears it, so every press
        # for the next fifteen minutes is refused with no visible cause. Fail it
        # now and release the claim.
        _release_worker(workspace_id, run_id)
        _fail_run(db, session, run_id, "the run could not be scheduled")
        raise

    return {"runId": run_id, "state": "queued"}


def _update_run(db: Any, session: Session, run_id: str, patch: Dict[str, Any]) -> None:
    """Patch a run that is still non-terminal, or refuse to write at all.

    The write is conditional on the run still being ``queued``, ``reading`` or
    ``analysing``: once anything — a poll, a start request — has marked it
    terminal, the worker stops instead of overwriting that verdict.
    """
    updated = scoped_update_where(
        db,
        session,
        "import_runs",
        run_id,
        patch,
        any_of={"state": list(ACTIVE_STATES)},
    )
    if not updated:
        raise RunNoLongerActive(run_id)


def _record_file(
    db: Any,
    session: Session,
    run_id: str,
    name: str,
    outcome: str,
    rows_imported: int,
    rows_skipped: int,
    reason: Optional[str],
) -> None:
    """Write one per-file result (BR1.12)."""
    digest = hashlib.md5(f"{run_id}:{name}".encode("utf-8")).hexdigest()
    row = {
        "id": f"rf-{digest[:16]}",
        "run_id": run_id,
        "file_name": name,
        "outcome": outcome,
        "rows_imported": rows_imported,
        "rows_skipped": rows_skipped,
        "reason": reason,
        "created_at": to_iso(now_utc()),
    }
    scoped_upsert(db, session, "import_run_files", [row], on_conflict="id")


def _existing_dedupe_keys(db: Any, session: Session) -> set:
    rows = scope(db, session, "feedback_records", "dedupe_key").execute().data or []
    return {row.get("dedupe_key") for row in rows if row.get("dedupe_key")}


def _ingest_files(
    db: Any,
    session: Session,
    run_id: str,
    files: Sequence[Tuple[str, bytes]],
    run_started: datetime,
    config: Settings,
) -> Dict[str, int]:
    """Read every CSV, import what is new, and return the running counts."""
    totals = {"files_read": 0, "rows_imported": 0, "rows_skipped": 0, "duplicates_skipped": 0, "imported_ids": []}
    seen_keys = _existing_dedupe_keys(db, session)

    for name, content in files:
        if not intake.is_csv(name):
            # BR1.1: other files are excluded and not counted as read.
            continue

        parsed = intake.parse_csv(name, content, config.MAX_FEEDBACK_TEXT_CHARS)
        if not parsed.readable:
            _record_file(db, session, run_id, name, "unreadable", 0, 0, parsed.reason)
            logger.info("Run %s: %s is unreadable (%s).", run_id, name, parsed.reason)
            _update_run(db, session, run_id, {"heartbeat_at": to_iso(now_utc())})
            continue

        rows = []
        duplicate_count = 0
        for parsed_row in parsed.rows:
            submitted_at = parsed_row.submitted_at or run_started
            key = intake.dedupe_key(
                session.workspace_id,
                parsed_row.text,
                parsed_row.submitted_at,
                name,
                parsed_row.source_row,
                parsed_row.date_was_missing,
            )
            if key in seen_keys:
                duplicate_count += 1
                continue
            seen_keys.add(key)
            rows.append(
                {
                    "id": intake.feedback_id_for(key),
                    "text": parsed_row.text,
                    "submitted_at": to_iso(submitted_at),
                    "rating": parsed_row.rating,
                    "customer_name": parsed_row.customer_name,
                    "submitter_name": None,
                    "submitter_email": None,
                    "submitter_address": None,
                    "source": "csv",
                    "source_file": name,
                    "source_row": parsed_row.source_row,
                    "dedupe_key": key,
                    "date_was_missing": parsed_row.date_was_missing,
                    "created_at": to_iso(now_utc()),
                }
            )

        if rows:
            scoped_insert_many(db, session, "feedback_records", rows)
            totals["imported_ids"].extend(str(row["id"]) for row in rows)

        totals["files_read"] += 1
        totals["rows_imported"] += len(rows)
        totals["rows_skipped"] += parsed.skipped
        totals["duplicates_skipped"] += duplicate_count

        _record_file(
            db,
            session,
            run_id,
            name,
            intake.outcome_for(len(rows), parsed.skipped),
            len(rows),
            parsed.skipped,
            None,
        )
        _update_run(
            db,
            session,
            run_id,
            {
                "heartbeat_at": to_iso(now_utc()),
                "files_read": totals["files_read"],
                "rows_imported": totals["rows_imported"],
                "rows_skipped": totals["rows_skipped"],
                "duplicates_skipped": totals["duplicates_skipped"],
            },
        )

    return totals


def _unanalysed_records(db: Any, session: Session, run_id: str) -> List[Dict[str, Any]]:
    """Every record in the workspace without a result for this run (BR2.6)."""
    records = (
        scope(db, session, "feedback_records", "id,text,customer_name,submitted_at")
        .execute()
        .data
        or []
    )
    done = {
        row.get("feedback_id")
        for row in scope(db, session, "analysis_results", "feedback_id").eq("run_id", run_id).execute().data or []
    }
    return [record for record in records if record.get("id") not in done]


def _prior_results(
    db: Any, session: Session, run_id: str, feedback_ids: Sequence[str]
) -> Dict[str, Dict[str, Any]]:
    """The newest reusable result for each record, from an earlier run.

    A record's text never changes — a duplicate is refused by its content key —
    so a classification computed on that text earlier is the same answer this run
    would pay the model for again. Two conditions make that sound:

    * the stored row must have been produced under the current
      ``ANALYSIS_VERSION``, because a prompt change changes what the answer means;
    * the row must be newer than nothing at all — an unknown provenance (version
      0, written before the column existed) is never reused.

    The read is restricted to the records this run is about to analyse, so its
    cost follows the run rather than the workspace's whole history. A very large
    set falls back to an unfiltered read: the query string has a length limit that
    a few thousand ids would exceed, and reading more is better than failing.
    """
    columns = (
        "feedback_id,run_id,sentiment,sentiment_score,category,"
        "category_substituted,key_phrase,provider,analysed_at,analysis_version"
    )
    query = scope(db, session, "analysis_results", columns)
    if feedback_ids and len(feedback_ids) <= 200:
        query = query.in_("feedback_id", list(feedback_ids))
    rows = query.order("analysed_at", desc=True).execute().data or []

    prior: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        feedback_id = row.get("feedback_id")
        if not feedback_id or row.get("run_id") == run_id:
            continue
        if int(row.get("analysis_version") or 0) != ANALYSIS_VERSION:
            continue
        prior.setdefault(str(feedback_id), row)
    return prior


def _reused_result(
    run_id: str, record: Dict[str, Any], previous: Dict[str, Any]
) -> Dict[str, Any]:
    """This run's copy of a result an earlier run already computed.

    ``analysed_at`` keeps the moment the classification was actually made; saying
    "now" would date an answer this run did not produce. ``provider`` is the one
    that produced it, for the same reason.
    """
    return {
        "id": f"ar-{run_id[:12]}-{str(record['id'])[:24]}",
        "feedback_id": record["id"],
        "run_id": run_id,
        "sentiment": previous.get("sentiment"),
        "sentiment_score": previous.get("sentiment_score"),
        "category": previous.get("category"),
        "category_substituted": bool(previous.get("category_substituted")),
        "key_phrase": previous.get("key_phrase"),
        "provider": previous.get("provider") or "unknown",
        "analysed_at": previous.get("analysed_at") or to_iso(now_utc()),
        "analysis_version": ANALYSIS_VERSION,
    }


def _analyse(
    db: Any,
    session: Session,
    run_id: str,
    provider: AnalysisProvider,
    config: Settings,
    imported_ids: Sequence[str] = (),
) -> int:
    """Classify the run's analysis set; raise ``ProviderError`` on provider failure.

    Records already classified by an earlier run are copied rather than asked
    again: identical text must not be paid for twice, and a re-run of the same
    folder has to still fill the dashboard.

    Progress is written per record, not per batch. The client streams this run, so
    a counter that moved once every 20 records would make the panel look stalled
    exactly when the provider is slow, which is the moment a person decides the
    app has hung.
    """
    pending = _unanalysed_records(db, session, run_id)
    # A record with no text has nothing to classify; asking the model about an
    # empty string stores an answer that then counts in CSAT and in a theme. The
    # legacy table's `text` column is nullable, so such a row can exist.
    classified_pending = [
        record for record in pending if str(record.get("text") or "").strip()
    ]
    blank = len(pending) - len(classified_pending)
    if blank:
        logger.warning("Run %s: %d record(s) carry no text and cannot be analysed.", run_id, blank)

    prior = _prior_results(
        db, session, run_id, [str(record["id"]) for record in classified_pending]
    )
    batch_size = max(1, config.ANALYSIS_BATCH_SIZE)
    analysed = 0
    refused = 0

    _update_run(
        db,
        session,
        run_id,
        {
            "heartbeat_at": to_iso(now_utc()),
            "rows_total": len(classified_pending),
            "rows_analysed": 0,
        },
    )

    reused: List[Dict[str, Any]] = []
    to_classify: List[Dict[str, Any]] = []
    own = {str(value) for value in imported_ids}
    for record in classified_pending:
        previous = prior.get(str(record.get("id")))
        if previous is None:
            to_classify.append(record)
        else:
            row = _reused_result(run_id, record, previous)
            # The dashboard reports the file this run imported, so the rows that
            # came in with it are marked. Reused answers for older records stay
            # unmarked and are what a duplicate-only re-run falls back to.
            row["imported_by_run"] = str(record.get("id")) in own
            reused.append(row)

    for start in range(0, len(reused), batch_size):
        chunk = reused[start : start + batch_size]
        scoped_upsert(db, session, "analysis_results", chunk, on_conflict="id")
        analysed += len(chunk)
        _update_run(
            db,
            session,
            run_id,
            {"heartbeat_at": to_iso(now_utc()), "rows_analysed": analysed},
        )

    for start in range(0, len(to_classify), batch_size):
        batch = to_classify[start : start + batch_size]
        results = []
        for record in batch:
            try:
                answer = analyse_record(record, provider, config.SENTIMENT_BAND)
            except ProviderPayloadError as exc:
                # One record the guard will not send must not cost the workspace
                # every other analysis it paid for. Masking is a single pass, so a
                # message like "@bob@mastodon" masks to "[handle]@mastodon" and is
                # refused; before this, the next run picked the same record up and
                # failed in exactly the same place, forever, with no delete path.
                refused += 1
                logger.warning(
                    "Run %s: skipped one record the analysis refused to send (%s).", run_id, exc
                )
                _update_run(db, session, run_id, {"heartbeat_at": to_iso(now_utc())})
                continue
            results.append(
                {
                    "id": f"ar-{run_id[:12]}-{str(record['id'])[:24]}",
                    "feedback_id": record["id"],
                    "run_id": run_id,
                    "imported_by_run": str(record.get("id")) in own,
                    "sentiment": answer["sentiment"],
                    "sentiment_score": answer["sentiment_score"],
                    "category": answer["category"],
                    "category_substituted": answer["category_substituted"],
                    "key_phrase": answer["key_phrase"],
                    "provider": answer["provider"],
                    "analysed_at": to_iso(now_utc()),
                    "analysis_version": ANALYSIS_VERSION,
                }
            )
            analysed += 1
            # One record can spend the 60 s read timeout and then a retry, so the
            # heartbeat moves per record as well as per batch: a batch of 20 slow
            # records must not look like a run that died (BR1.9).
            _update_run(
                db,
                session,
                run_id,
                {"heartbeat_at": to_iso(now_utc()), "rows_analysed": analysed},
            )
        if results:
            scoped_upsert(db, session, "analysis_results", results, on_conflict="id")

    if refused and analysed == 0:
        # Nothing could be sent at all. Completing here would leave the dashboard
        # pinned to a run with no results, which is the empty panel this Unit has
        # already been bitten by; a named failure tells the person what happened.
        raise ProviderPayloadError(
            f"Every record in this run was refused by the analysis guard ({refused})."
        )

    return analysed


def _previous_completed_run(
    db: Any, session: Session, run_id: str, started_at: str
) -> Optional[Dict[str, Any]]:
    """The completed run this one follows, or None when nothing came before.

    The start comparison is inclusive. The platform clock ticks in steps of about
    15 ms, so two runs created inside one tick can share a microsecond-identical
    ``started_at``; a strict ``<`` then hid the predecessor and left the trend with
    nothing to compare (BR5.5). An equal start is always a predecessor, never this
    run: a workspace runs one run at a time, and starts are now issued strictly
    increasing.
    """
    rows = scope(db, session, "import_runs").eq("state", "completed").execute().data or []
    earlier = [
        row
        for row in rows
        if row.get("id") != run_id
        and str(row.get("started_at") or "") <= str(started_at)
    ]
    if not earlier:
        return None
    return max(
        earlier,
        key=lambda row: (
            str(row.get("started_at") or ""),
            str(row.get("finished_at") or ""),
        ),
    )


def _results_for_run(db: Any, session: Session, run_id: str) -> List[Dict[str, Any]]:
    return (
        scope(
            db,
            session,
            "analysis_results",
            "feedback_id,sentiment,sentiment_score,category,key_phrase",
        )
        .eq("run_id", run_id)
        .execute()
        .data
        or []
    )


def _persist_insights(
    db: Any,
    session: Session,
    run_id: str,
    started_at: str,
    config: Settings | None = None,
) -> None:
    """Regroup themes, refresh mentions, recommendations and trends after a run."""
    active = config or default_settings
    workspace_id = session.workspace_id
    analysed = _results_for_run(db, session, run_id)
    built = themes.build_themes(workspace_id, analysed)
    touched = to_iso(now_utc())

    existing_rows = scope(db, session, "themes").execute().data or []
    existing = {row["id"]: row for row in existing_rows}

    theme_rows = []
    for theme in built:
        previous = existing.get(theme["themeId"])
        theme_rows.append(
            {
                "id": theme["themeId"],
                "title": theme["title"],
                "category": theme["category"],
                "polarity": theme["polarity"],
                "state": "active",
                "mention_count": int(theme["mentionCount"]),
                "last_run_mention_count": int(theme["mentionCount"]),
                "last_run_id": run_id,
                "first_seen_at": (previous or {}).get("first_seen_at") or started_at,
                "last_seen_at": touched,
            }
        )

    # A theme absent from this run becomes dormant but keeps its identity, so a
    # trend can still show it coming back (Theme state machine).
    current_ids = {row["id"] for row in theme_rows}
    dormant_rows = []
    for theme_id, row in existing.items():
        if theme_id not in current_ids and row.get("state") != "dormant":
            dormant_rows.append(
                {
                    **row,
                    "state": "dormant",
                    "last_run_mention_count": 0,
                    "last_run_id": run_id,
                }
            )

    if theme_rows:
        scoped_upsert(db, session, "themes", theme_rows, on_conflict="id")
    if dormant_rows:
        scoped_upsert(db, session, "themes", dormant_rows, on_conflict="id")

    scoped_delete_where(db, session, "theme_mentions", run_id=run_id)
    mention_rows = []
    for theme in built:
        for mention in theme["mentions"]:
            digest = hashlib.md5(
                f"{theme['themeId']}:{mention['feedbackId']}".encode("utf-8")
            ).hexdigest()
            mention_rows.append(
                {
                    "id": f"mt-{digest[:16]}",
                    "theme_id": theme["themeId"],
                    "feedback_id": mention["feedbackId"],
                    "run_id": run_id,
                    "polarity": theme["polarity"],
                    "weight": mention["weight"],
                    "created_at": touched,
                }
            )
    if mention_rows:
        scoped_upsert(db, session, "theme_mentions", mention_rows, on_conflict="id")

    scoped_delete_where(db, session, "recommendations", run_id=run_id)
    # BR5.6 covers the complaint *view*, so a theme below the mention threshold
    # gets no action: recommending something the panel hides is a defect.
    complaint_view = themes.split_views(
        themes.visible_themes(built, active.THEME_MIN_MENTIONS)
    )["complained"]
    recommendation_rows = []
    for action in themes.recommendations_for(complaint_view):
        digest = hashlib.md5(f"{run_id}:{action['themeId']}".encode("utf-8")).hexdigest()
        recommendation_rows.append(
            {
                "id": f"rec-{digest[:16]}",
                "theme_id": action["themeId"],
                "run_id": run_id,
                "action": action["action"],
                "evidence": action["evidence"],
                "status": "open",
                "created_at": touched,
            }
        )
    if recommendation_rows:
        scoped_upsert(db, session, "recommendations", recommendation_rows, on_conflict="id")

    _write_trends(db, session, run_id, started_at, built, touched)


def _write_trends(
    db: Any,
    session: Session,
    run_id: str,
    started_at: str,
    built: List[Dict[str, Any]],
    touched: str,
) -> None:
    """Compare this run's theme counts with the previous completed run (BR5.5)."""
    scoped_delete_where(db, session, "trend_points", run_id=run_id)
    previous = _previous_completed_run(db, session, run_id, started_at)
    if previous is None:
        return

    previous_results = _results_for_run(db, session, previous["id"])
    if not previous_results:
        # The previous run analysed nothing (a run that only skipped duplicates,
        # before results were reused). Reporting every theme as +100% against it
        # would be a comparison with no measurement behind it; BR5.5 says there
        # is nothing to compare, so nothing is drawn.
        return

    previous_themes = themes.build_themes(session.workspace_id, previous_results)
    before = {theme["themeId"]: int(theme["mentionCount"]) for theme in previous_themes}

    points = []
    for theme in built:
        was = before.get(theme["themeId"], 0)
        is_now = int(theme["mentionCount"])
        if was == is_now:
            continue
        direction = "up" if is_now > was else "down"
        delta_percent = round(((is_now - was) / was) * 100, 1) if was > 0 else 100.0
        digest = hashlib.md5(f"{run_id}:{theme['themeId']}".encode("utf-8")).hexdigest()
        points.append(
            {
                "id": f"tr-{digest[:16]}",
                "theme_id": theme["themeId"],
                "run_id": run_id,
                "direction": direction,
                "delta_percent": delta_percent,
                "computed_at": touched,
            }
        )

    if points:
        scoped_upsert(db, session, "trend_points", points, on_conflict="id")


def _close_provider(provider: AnalysisProvider) -> None:
    """Close the provider's HTTP client if it holds one, never masking a failure."""
    close = getattr(provider, "close", None)
    if not callable(close):
        return
    try:
        close()
    except Exception as exc:  # noqa: BLE001 - closing must not change the run's outcome
        logger.warning("Closing the provider failed: %s", type(exc).__name__)


def execute_run(
    db: Any,
    session: Session,
    run_id: str,
    files: Sequence[Tuple[str, bytes]],
    provider: AnalysisProvider,
    config: Settings | None = None,
) -> str:
    """Execute one run to a terminal state and return that state.

    Never raises: a failure is written to the run so the poller can show the
    cause and offer a retry (BR8.2). The provider is closed on every path, so a
    finished run holds no socket.
    """
    active = config or default_settings
    try:
        return _execute(db, session, run_id, files, provider, active)
    finally:
        _close_provider(provider)


def _execute(
    db: Any,
    session: Session,
    run_id: str,
    files: Sequence[Tuple[str, bytes]],
    provider: AnalysisProvider,
    active: Settings,
) -> str:
    run = load_run(db, session, run_id)
    if run is None:
        logger.error("Run %s was scheduled but no longer exists.", run_id)
        return "failed"
    if run.get("state") in TERMINAL_STATES:
        return str(run.get("state"))

    started_at = str(run.get("started_at") or to_iso(now_utc()))
    run_started = parse_iso(started_at) or now_utc()

    try:
        _update_run(
            db,
            session,
            run_id,
            {
                "state": "reading",
                "heartbeat_at": to_iso(now_utc()),
                # Only the CSVs count: a README and a .txt in the folder are
                # ignored, and counting them would leave the bar short of done.
                "files_total": sum(1 for name, _ in files if intake.is_csv(name)),
            },
        )
        totals = _ingest_files(db, session, run_id, files, run_started, active)

        if totals["rows_imported"] == 0 and totals["duplicates_skipped"] == 0:
            # BR1.7: nothing in the folder could be used, so there is nothing to
            # analyse and the dashboard keeps serving the previous completed run.
            terminal = "completed_no_usable_records"
            _update_run(
                db,
                session,
                run_id,
                {
                    "state": terminal,
                    "finished_at": to_iso(now_utc()),
                    "heartbeat_at": to_iso(now_utc()),
                    "files_read": totals["files_read"],
                    "rows_imported": totals["rows_imported"],
                    "rows_skipped": totals["rows_skipped"],
                    "duplicates_skipped": totals["duplicates_skipped"],
                },
            )
            return terminal

        # A run whose every row was a duplicate is a clean run (BR2.5) and it still
        # has work to do: the records are in the workspace from an earlier run, so
        # it analyses them (reusing the stored results) and produces this run's
        # dashboard. Returning here instead left the newest completed run holding
        # no results, and the dashboard pinned to it showed nothing at all.
        _update_run(
            db,
            session,
            run_id,
            {"state": "analysing", "heartbeat_at": to_iso(now_utc())},
        )
        _analyse(db, session, run_id, provider, active, imported_ids=totals["imported_ids"])
        _persist_insights(db, session, run_id, started_at, active)

        _update_run(
            db,
            session,
            run_id,
            {
                "state": "completed",
                "finished_at": to_iso(now_utc()),
                "heartbeat_at": to_iso(now_utc()),
                "files_read": totals["files_read"],
                "rows_imported": totals["rows_imported"],
                "rows_skipped": totals["rows_skipped"],
                "duplicates_skipped": totals["duplicates_skipped"],
            },
        )
        return "completed"

    except RunNoLongerActive:
        # A poll or a start request already marked the run terminal; that verdict
        # stands and this worker writes nothing more over it.
        current = load_run(db, session, run_id) or {}
        state = str(current.get("state") or "failed")
        logger.warning("Run %s was already %s; the worker stopped without overwriting it.", run_id, state)
        return state
    except ProviderError as exc:
        logger.warning("Run %s failed at the provider: %s", run_id, exc)
        _fail_run(db, session, run_id, PROVIDER_CAUSE)
        return "failed"
    except ProviderPayloadError as exc:
        # BR3.1/BR3.6: text that still carries an identifier is never sent, and
        # the run says so rather than storing a substitute result.
        logger.warning("Run %s refused an unsafe payload: %s", run_id, exc)
        _fail_run(db, session, run_id, "analysis refused to send unmasked text")
        return "failed"
    except Exception as exc:  # noqa: BLE001 - the run must reach a terminal state
        # The exception's own text is redacted before it reaches a log line: it
        # can quote the record that caused it. The traceback is not logged for
        # the same reason, so the type is named instead.
        logger.error("Run %s crashed: %s", run_id, redact(f"{type(exc).__name__}: {exc}"))
        _fail_run(db, session, run_id, f"an unexpected error ({type(exc).__name__})")
        return "failed"


def read_run(
    db: Any,
    session: Session,
    run_id: str,
    config: Settings | None = None,
) -> Dict[str, Any]:
    """Return the poll payload for one run, clearing a stalled run first."""
    active = config or default_settings
    run = load_run(db, session, run_id)
    if run is None:
        raise not_found("That run does not exist in this workspace.")

    if run.get("state") not in TERMINAL_STATES and _is_stalled(run, active.RUN_STALL_MINUTES):
        _fail_run(db, session, run_id, STALL_CAUSE)
        run = load_run(db, session, run_id) or run

    files = (
        scope(db, session, "import_run_files")
        .eq("run_id", run_id)
        .execute()
        .data
        or []
    )
    files.sort(key=lambda row: str(row.get("file_name") or ""))

    return {
        "runId": run["id"],
        "state": run.get("state"),
        "files": [
            {
                "name": row.get("file_name"),
                "outcome": row.get("outcome"),
                "rowsImported": int(row.get("rows_imported") or 0),
                "rowsSkipped": int(row.get("rows_skipped") or 0),
                "reason": row.get("reason"),
            }
            for row in files
        ],
        "counts": _counts(run),
        "error": run.get("error_cause"),
        "startedAt": run.get("started_at"),
        "finishedAt": run.get("finished_at"),
        "heartbeatAt": run.get("heartbeat_at"),
    }
