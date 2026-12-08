"""Dashboard reads, pinned to the last completed run (BR5.5–BR5.8).

The dashboard never reads a run that is still in progress: half-written analysis
is never shown. If a run is executing, the previous completed run is served; if
none has completed, the empty state names the first action (BR6.4).
"""

from typing import Any, Dict, Optional

from app.config import Settings, settings as default_settings
from app.core.scope import scope
from app.core.session import Session
from app.services import metrics, themes


def last_completed_run(db: Any, session: Session) -> Optional[Dict[str, Any]]:
    """The most recently finished completed run, or None.

    The finish time is the primary key and the start time breaks a tie: two runs
    can finish inside one ~15 ms clock tick, and on equal keys a sort would keep
    the older run first and serve the previous run's dashboard after a new one
    completed. Starts are issued strictly increasing, so the tie-break names the
    run that really came last.
    """
    rows = scope(db, session, "import_runs").eq("state", "completed").execute().data or []
    if not rows:
        return None
    return max(
        rows,
        key=lambda row: (
            str(row.get("finished_at") or ""),
            str(row.get("started_at") or ""),
        ),
    )


def _previous_completed_run(
    db: Any, session: Session, run: Dict[str, Any]
) -> Optional[str]:
    """The completed run that finished before ``run``, or None (BR5.5).

    Ordered by the same key `last_completed_run` uses — finish time, start time as
    the tie-break — so "the previous run" and "the last run" cannot disagree about
    which run came first.
    """
    rows = scope(db, session, "import_runs").eq("state", "completed").execute().data or []
    finished = str(run.get("finished_at") or "")
    started = str(run.get("started_at") or "")
    earlier = [
        row
        for row in rows
        if row.get("id") != run.get("id")
        and (str(row.get("finished_at") or ""), str(row.get("started_at") or "")) < (finished, started)
    ]
    if not earlier:
        return None
    return max(
        earlier,
        key=lambda row: (str(row.get("finished_at") or ""), str(row.get("started_at") or "")),
    )["id"]


def _empty_payload(run_id: Optional[str]) -> Dict[str, Any]:
    return {
        "runId": run_id,
        "startedAt": None,
        "finishedAt": None,
        "previousRunId": None,
        "empty": True,
        "metrics": {
            "csat": None,
            "nps": None,
            "sentiment": None,
            "records": 0,
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "csatIsProxy": True,
            "npsIsProxy": True,
        },
        "loved": [],
        "complained": [],
        "recommendations": [],
        "trends": [],
        "counts": {"filesRead": 0, "rowsImported": 0, "rowsSkipped": 0, "duplicatesSkipped": 0},
        "files": [],
        "message": "Choose a folder of CSV files and press Run analysis to see the first results.",
    }


def _public_theme(theme: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "themeId": theme["themeId"],
        "title": theme["title"],
        "category": theme["category"],
        "polarity": theme["polarity"],
        "mentionCount": int(theme.get("mentionCount", 0)),
        "meanIntensity": float(theme.get("meanIntensity", 0.0)),
    }


def build_dashboard(
    db: Any,
    session: Session,
    config: Settings | None = None,
) -> Dict[str, Any]:
    """Build both views, the three figures, recommendations and trends (WF3)."""
    active = config or default_settings
    run = last_completed_run(db, session)
    if run is None:
        return _empty_payload(None)

    run_id = run["id"]
    analysed = (
        scope(
            db,
            session,
            "analysis_results",
            "feedback_id,sentiment,sentiment_score,category,key_phrase,imported_by_run",
        )
        .eq("run_id", run_id)
        .execute()
        .data
        or []
    )

    # The report answers for the file(s) this run imported, not for every record
    # the workspace has ever held. Analyses made for this run carry the mark, so a
    # 2-row upload reports 2 records instead of repeating the previous 76. A run
    # that imported only duplicates marks none; it then falls back to the whole
    # run so a re-press of Run analysis does not blank the dashboard.
    own = [row for row in analysed if row.get("imported_by_run")]
    if own:
        analysed = own

    built = themes.build_themes(session.workspace_id, analysed)
    visible = themes.visible_themes(built, active.THEME_MIN_MENTIONS)
    views = themes.split_views(visible)

    recommendation_rows = (
        scope(db, session, "recommendations").eq("run_id", run_id).execute().data or []
    )
    trend_rows = scope(db, session, "trend_points").eq("run_id", run_id).execute().data or []
    title_by_theme = {theme["themeId"]: theme["title"] for theme in built}

    # BR5.6: the panel shows exactly the complaint view, in that view's order.
    # Rows are re-derived here from the rebuilt themes rather than trusted from
    # the table's own order, so a hash-ordered id can never set the sequence.
    complaint_ids = [theme["themeId"] for theme in views["complained"]]
    rank_by_theme = {theme_id: index for index, theme_id in enumerate(complaint_ids)}
    shown_recommendations = sorted(
        (row for row in recommendation_rows if row.get("theme_id") in rank_by_theme),
        key=lambda row: rank_by_theme[str(row.get("theme_id"))],
    )

    file_rows = (
        scope(db, session, "import_run_files").eq("run_id", run_id).execute().data or []
    )
    file_rows.sort(key=lambda row: str(row.get("file_name") or ""))

    return {
        "runId": run_id,
        "startedAt": run.get("started_at"),
        "finishedAt": run.get("finished_at"),
        # Explicitly None on a first run (not absent): the report distinguishes
        # "there is no predecessor" from "the read did not say" (BR11.12).
        "previousRunId": _previous_completed_run(db, session, run),
        "empty": False,
        "metrics": metrics.compute_metrics(analysed),
        "loved": [_public_theme(theme) for theme in views["loved"]],
        "complained": [_public_theme(theme) for theme in views["complained"]],
        "recommendations": [
            {
                "recommendationId": row.get("id"),
                "themeId": row.get("theme_id"),
                "action": row.get("action"),
                "evidence": row.get("evidence"),
                "status": row.get("status", "open"),
            }
            for row in shown_recommendations
        ],
        "trends": [
            {
                "themeLabel": title_by_theme.get(row.get("theme_id"), "Removed theme"),
                "direction": row.get("direction"),
                "deltaPercent": float(row.get("delta_percent") or 0.0),
                "computedAt": row.get("computed_at"),
            }
            for row in sorted(trend_rows, key=lambda row: str(row.get("id") or ""))
        ],
        "counts": {
            "filesRead": int(run.get("files_read") or 0),
            "rowsImported": int(run.get("rows_imported") or 0),
            "rowsSkipped": int(run.get("rows_skipped") or 0),
            "duplicatesSkipped": int(run.get("duplicates_skipped") or 0),
        },
        "files": [
            {
                "name": row.get("file_name"),
                "outcome": row.get("outcome"),
                "rowsImported": int(row.get("rows_imported") or 0),
                "rowsSkipped": int(row.get("rows_skipped") or 0),
                "reason": row.get("reason"),
            }
            for row in file_rows
        ],
        "message": None,
    }


def record_page(
    db: Any,
    session: Session,
    page: int = 1,
    size: int = 50,
) -> Dict[str, Any]:
    """Return one page of records with their latest analysis (C1 ``GET /feedback``).

    Offset paging over a few thousand rows is enough for v1 and needs no cursor
    bookkeeping; the ordering is by submission time, newest first.
    """
    records = scope(db, session, "feedback_records").execute().data or []
    records.sort(key=lambda row: str(row.get("submitted_at") or ""), reverse=True)

    run = last_completed_run(db, session)
    analysis_by_feedback: Dict[str, Dict[str, Any]] = {}
    if run is not None:
        for result in (
            scope(
                db,
                session,
                "analysis_results",
                "feedback_id,sentiment,sentiment_score,category,key_phrase",
            )
            .eq("run_id", run["id"])
            .execute()
            .data
            or []
        ):
            analysis_by_feedback[str(result.get("feedback_id"))] = result

    start = (page - 1) * size
    window = records[start : start + size]

    return {
        "total": len(records),
        "page": page,
        "size": size,
        "runId": run["id"] if run is not None else None,
        "records": [
            {
                "feedbackId": row.get("id"),
                "text": row.get("text"),
                "submittedAt": row.get("submitted_at"),
                "rating": row.get("rating"),
                "customerName": row.get("customer_name"),
                "source": row.get("source"),
                "sourceFile": row.get("source_file"),
                "sentiment": analysis_by_feedback.get(str(row.get("id")), {}).get("sentiment"),
                "sentimentScore": analysis_by_feedback.get(str(row.get("id")), {}).get("sentiment_score"),
                "category": analysis_by_feedback.get(str(row.get("id")), {}).get("category"),
            }
            for row in window
        ],
    }
