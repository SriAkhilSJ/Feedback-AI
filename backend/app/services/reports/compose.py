"""Compose the six sections from the dashboard payload (BR11.3–BR11.12).

Pure: no database, no library, no clock beyond the `generated_at` a caller passes.
That is what lets five of the six kinds of test run without a database, and what
keeps the two formats from drifting — they render the same list this module returns.

The rule the whole module obeys: **it renders, it does not compute**. Themes, ranks,
the threshold, the three figures, the recommendations and the trend comparison are
U1's. What happens here is choosing a sentence and formatting a number.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.logfields import at_now
from app.services.reports.facts import ReportFact, ReportRunFacts, ReportSection

#: The sentence a figure prints when there is no measurement. Never `0` (BR11.7).
NOT_MEASURED = "n/a - no analysed records"
#: The sentence a figure prints when its read failed. Distinct from the above.
UNREADABLE = "n/a - could not be read"

#: How each figure prints. One function, both renderers, so paper and CSV agree.
PRECISION = {
    "csat": 1,
    "nps": 1,
    "sentiment": 3,
    "meanIntensity": 2,
    "deltaPercent": 1,
}


def format_figure(item: str, value: Any, unit: Optional[str] = None) -> str:
    """Render one figure at the precision its source carries (BR11.17)."""
    if value is None:
        return NOT_MEASURED
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return str(value)
    places = PRECISION.get(item)
    if places is None:
        return str(value)
    rendered = f"{value:.{places}f}"
    if item == "deltaPercent" and value > 0:
        rendered = f"+{rendered}"
    if unit == "%":
        return f"{rendered}%"
    return rendered


def _fact(section: str, item: str, value: Any, **kwargs: Any) -> ReportFact:
    return ReportFact(section=section, item=item, value=value, **kwargs)


def _summary(
    dashboard: Dict[str, Any],
    session: Any,
    metadata: Dict[str, Any],
    record_count: Optional[int],
    date_from: Optional[str],
    date_to: Optional[str],
    generated_at: str,
) -> ReportSection:
    counts = dashboard.get("counts") or {}
    facts: List[ReportFact] = [
        _fact("summary", "document_type", "customer feedback report", label="Document"),
        _fact("summary", "workspace", metadata["workspace"], label="Workspace"),
        _fact("summary", "workspace_slug", metadata["workspace_slug"], label="Slug"),
        _fact("summary", "run_id", dashboard.get("runId"), label="Run"),
        _fact("summary", "run_started_at", dashboard.get("startedAt"), label="Run started"),
        _fact("summary", "run_finished_at", dashboard.get("finishedAt"), label="Run finished"),
        _fact("summary", "generated_at", generated_at, label="Generated"),
        _fact("summary", "files_read", counts.get("filesRead", 0), unit="count", label="Files read"),
        _fact("summary", "rows_imported", counts.get("rowsImported", 0), unit="count", label="Rows imported"),
        _fact("summary", "rows_skipped", counts.get("rowsSkipped", 0), unit="count", label="Rows skipped"),
        _fact(
            "summary",
            "duplicates_skipped",
            counts.get("duplicatesSkipped", 0),
            unit="count",
            label="Duplicates skipped",
        ),
        _fact(
            "summary",
            "records_analysed",
            (dashboard.get("metrics") or {}).get("records", 0),
            unit="count",
            label="Records analysed",
        ),
        _fact(
            "summary",
            "workspace_records",
            record_count,
            unit="count",
            label="Records in this workspace",
        ),
        _fact("summary", "feedback_date_from", date_from, unit="date", label="Feedback from"),
        _fact("summary", "feedback_date_to", date_to, unit="date", label="Feedback to"),
    ]
    for row in dashboard.get("files") or []:
        name = str(row.get("name") or "unknown file")
        facts.extend(
            [
                _fact("summary", "file_outcome", row.get("outcome"), label=name, note=row.get("reason")),
                _fact("summary", "file_rows_imported", row.get("rowsImported", 0), unit="count", label=name),
                _fact("summary", "file_rows_skipped", row.get("rowsSkipped", 0), unit="count", label=name),
            ]
        )
    return ReportSection(key="summary", facts=facts)


def _labelled(item: str, value: Any, label: str, unit: Optional[str] = None) -> ReportFact:
    return _fact("satisfaction", item, value, unit=unit, label=label)


def _satisfaction(dashboard: Dict[str, Any]) -> ReportSection:
    metrics = dashboard.get("metrics") or {}
    analysed = int(metrics.get("records") or 0)
    proxy_note = "Sentiment-derived proxy, not a surveyed rating."
    facts = [
        _labelled("csat", metrics.get("csat"), "CSAT (sentiment-derived proxy)", "%"),
        _labelled("nps", metrics.get("nps"), "NPS (sentiment-derived proxy)", "score"),
        _labelled("sentiment", metrics.get("sentiment"), "Mean sentiment score", "score"),
        _labelled("positive", metrics.get("positive", 0), "Positive records", "count"),
        _labelled("neutral", metrics.get("neutral", 0), "Neutral records", "count"),
        _labelled("negative", metrics.get("negative", 0), "Negative records", "count"),
        _labelled("analysed", analysed, "Records analysed", "count"),
    ]
    for fact in facts[:3]:
        fact.note = proxy_note
        fact.note += " " + _derivation(fact.item)
    facts.append(
        _fact(
            "satisfaction",
            "satisfaction_note",
            proxy_note,
            label="How these figures are derived",
            note=(
                "CSAT is the share of positive records; NPS is the positive share minus the "
                "negative share, on a -100 to +100 scale; the sentiment score is the mean "
                "model score. None of them is a survey response."
            ),
        )
    )
    return ReportSection(key="satisfaction", facts=facts)


def _derivation(item: str) -> str:
    """This Unit's own constant, quoting `metrics.py` (BR11.6, TS-U4-9)."""
    return {
        "csat": "CSAT = positive share of analysed records, one decimal (metrics.csat_percent).",
        "nps": "NPS = positive share minus negative share, one decimal (metrics.nps_score).",
        "sentiment": "Mean of the model's sentiment scores, three decimals (metrics.mean_sentiment).",
    }[item]


def _themes(key: str, rows: List[Dict[str, Any]], threshold: int) -> ReportSection:
    noun = "loved" if key == "loved" else "complaint"
    if not rows:
        return ReportSection(
            key=key,
            empty_case=(
                f"No {noun} theme met the reporting threshold of {threshold} mentions in this run."
            ),
        )
    facts = []
    for rank, row in enumerate(rows, start=1):
        title = str(row.get("title") or "Untitled theme")
        facts.append(
            _fact(
                key,
                "theme",
                row.get("mentionCount", 0),
                unit="count",
                label=title,
                note=f"category={row.get('category')}; mean_intensity={format_figure('meanIntensity', row.get('meanIntensity'))}",
                rank=rank,
            )
        )
    return ReportSection(key=key, facts=facts)


def _recommendations(
    rows: List[Dict[str, Any]], complained: List[Dict[str, Any]], threshold: int
) -> ReportSection:
    if not rows:
        return ReportSection(
            key="recommendations",
            empty_case=(
                f"No recommendation: no complaint theme met the {threshold}-mention "
                "threshold, so there was nothing to act on."
            ),
        )
    title_by_theme = {str(row.get("themeId")): row.get("title") for row in complained}
    facts = []
    for rank, row in enumerate(rows, start=1):
        title = title_by_theme.get(str(row.get("themeId"))) or "theme no longer in this run"
        facts.append(
            _fact(
                "recommendations",
                "recommendation",
                row.get("action"),
                unit="action",
                label=str(title),
                note=row.get("evidence"),
                rank=rank,
            )
        )
    return ReportSection(key="recommendations", facts=facts)


def _trends(dashboard: Dict[str, Any]) -> ReportSection:
    """BR11.12's three branches, told apart by what the read actually said."""
    previous = dashboard.get("previousRunId", "__absent__")
    if previous == "__absent__":
        return ReportSection(key="trends", empty_case="No trend change to report.")
    if previous is None:
        return ReportSection(
            key="trends",
            empty_case="This is the first completed run, so there is nothing to compare.",
        )
    rows = dashboard.get("trends") or []
    if not rows:
        return ReportSection(
            key="trends", empty_case="No theme changed frequency against the previous run."
        )
    ordered = sorted(
        rows,
        key=lambda row: (-abs(float(row.get("deltaPercent") or 0.0)), str(row.get("themeLabel") or "").casefold()),
    )
    facts = [
        _fact(
            "trends",
            "trend",
            row.get("deltaPercent"),
            unit="percent_change",
            label=str(row.get("themeLabel") or "Untitled theme"),
            note=f"direction={row.get('direction')}; computed_at={row.get('computedAt')}",
        )
        for row in ordered
    ]
    return ReportSection(key="trends", facts=facts)


def compose(
    dashboard: Dict[str, Any],
    session: Any,
    threshold: int,
    record_count: Optional[int] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    generated_at: Optional[str] = None,
) -> ReportRunFacts:
    """Build every fact one document carries, in section order."""
    stamp = generated_at or at_now()
    metadata = {
        "workspace": getattr(session, "workspace_name", "") or "Workspace",
        "workspace_slug": getattr(session, "workspace_slug", "") or "",
    }
    run_id = str(dashboard.get("runId") or "run-unknown")
    facts = ReportRunFacts(
        workspace_name=metadata["workspace"],
        workspace_slug=metadata["workspace_slug"],
        run_id=run_id,
        generated_at=stamp,
    )
    facts.sections = [
        _summary(dashboard, session, metadata, record_count, date_from, date_to, stamp),
        _satisfaction(dashboard),
        _themes("loved", dashboard.get("loved") or [], threshold),
        _themes("complained", dashboard.get("complained") or [], threshold),
        _recommendations(
            dashboard.get("recommendations") or [], dashboard.get("complained") or [], threshold
        ),
        _trends(dashboard),
    ]
    return facts


def today_stamp(moment: Optional[datetime] = None) -> str:
    """`YYYY-MM-DD` in UTC, for a filename."""
    return (moment or datetime.now(timezone.utc)).strftime("%Y-%m-%d")
