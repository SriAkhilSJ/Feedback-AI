"""The PDF: six sections, one fact list, reportlab (BR11.13, BR11.16).

The only module that imports reportlab, and the only place a string meets
`Paragraph` — which parses its input as XML. Every customer-derived value goes
through `html.escape` here, once, on the way in. The shared fact is never escaped:
the CSV writer reads the same value and an escaped `&amp;` would be a defect in
the file (BR11.16).
"""

import contextvars
import html
import io
import logging
from typing import Any, Dict, List, Optional, Tuple

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.reports import compose as composer
from app.services.reports.facts import ReportFact, ReportRunFacts, ReportSection

logger = logging.getLogger(__name__)

#: The faces ship inside the reportlab wheel, so no binary lives in this repository.
_FONTS: Tuple[Tuple[str, str], ...] = (
    ("Vera", "Vera.ttf"),
    ("VeraBd", "VeraBd.ttf"),
    ("VeraIt", "VeraIt.ttf"),
)
_registered = False
#: section -> how many characters this render had to replace (BR11.13).
#: A ContextVar, not a module global: the route runs in a threadpool, and two
#: concurrent renders must not add their counts together.
_SUBSTITUTIONS: "contextvars.ContextVar[Dict[str, int]]" = contextvars.ContextVar(
    "report_substitutions", default={}
)

STANDING_NOTE = (
    "Satisfaction figures in this report are derived from sentiment analysis, not from a survey."
)
PROXY_FOOTER = "CSAT and NPS are sentiment-derived proxies, not surveyed ratings."

COLUMNS: Dict[str, List[int]] = {
    "summary": [60 * mm, 114 * mm],
    "files": [90 * mm, 30 * mm, 27 * mm, 27 * mm],
    "satisfaction": [70 * mm, 40 * mm, 64 * mm],
    "loved": [12 * mm, 77 * mm, 30 * mm, 27 * mm, 28 * mm],
    "complained": [12 * mm, 77 * mm, 30 * mm, 27 * mm, 28 * mm],
    "recommendations": [12 * mm, 40 * mm, 80 * mm, 42 * mm],
    "trends": [86 * mm, 26 * mm, 26 * mm, 36 * mm],
}


def _styles() -> Dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("title", parent=base["Title"], fontName="VeraBd", fontSize=18, leading=22),
        "subtitle": ParagraphStyle("subtitle", parent=base["Normal"], fontName="Vera", fontSize=12, leading=16),
        "heading": ParagraphStyle("heading", parent=base["Heading2"], fontName="VeraBd", fontSize=13, leading=17),
        "caption": ParagraphStyle("caption", parent=base["Normal"], fontName="VeraIt", fontSize=9, leading=12),
        "body": ParagraphStyle("body", parent=base["Normal"], fontName="Vera", fontSize=10, leading=13),
        "cell": ParagraphStyle("cell", parent=base["Normal"], fontName="Vera", fontSize=8.5, leading=10.5),
        "head": ParagraphStyle("head", parent=base["Normal"], fontName="VeraBd", fontSize=8.5, leading=10.5),
        "empty": ParagraphStyle("empty", parent=base["Normal"], fontName="VeraIt", fontSize=9, leading=12),
        "note": ParagraphStyle("note", parent=base["Normal"], fontName="VeraIt", fontSize=8.5, leading=11),
    }


def _register_fonts() -> None:
    global _registered
    if _registered:
        return
    for name, filename in _FONTS:
        try:
            pdfmetrics.registerFont(TTFont(name, filename))
        except Exception:  # noqa: BLE001 - a missing face falls back to Helvetica
            logger.warning("[report] outcome=font_missing face=%s", name)
    _registered = True


def _char_map() -> set:
    """The code points the registered face can draw (BR11.13)."""
    try:
        face = pdfmetrics.getFont("Vera").face
        return {int(code) for code in face.charToGlyph.keys()}
    except Exception:  # noqa: BLE001 - no face map means no substitution claim
        return set()


def _substitute(text: str, drawable: set) -> Tuple[str, int]:
    """Replace a character the font cannot draw with U+FFFD, counting it."""
    if not drawable:
        return text, 0
    replaced = 0
    out = []
    for char in text:
        if ord(char) in drawable or char in "\n\t":
            out.append(char)
        else:
            out.append("\ufffd")
            replaced += 1
    return "".join(out), replaced


def _p(text: Any, style: ParagraphStyle, section: Optional[str] = None) -> Paragraph:
    """The one place a string meets `Paragraph` (BR11.16).

    `section` is where a substituted glyph is counted: the character itself is never
    logged, because it may be the only copy of what a customer wrote (BR11.13).
    """
    raw = str(text if text is not None else "")
    if section is not None:
        substituted_text, replaced = _substitute(raw, _char_map())
        if replaced:
            counts = dict(_SUBSTITUTIONS.get())
            counts[section] = counts.get(section, 0) + replaced
            _SUBSTITUTIONS.set(counts)
        raw = substituted_text
    return Paragraph(html.escape(raw), style)


def _cell_text(fact: ReportFact) -> str:
    """A value as it prints: figures through the shared formatter, `n/a` for None."""
    if fact.value is None:
        return composer.UNREADABLE if fact.unit == "count" else composer.NOT_MEASURED
    if isinstance(fact.value, (int, float)) and not isinstance(fact.value, bool):
        return composer.format_figure(fact.item, fact.value, fact.unit)
    return str(fact.value)


def _table(rows: List[List[Any]], widths: List[float]) -> Table:
    table = Table(rows, colWidths=widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return table


def _summary_story(section: ReportSection, styles: Dict[str, ParagraphStyle]) -> List[Any]:
    """Section 1: the key/value rows, then the per-file table."""
    sec = section.key
    summary = [fact for fact in section.facts if not fact.item.startswith("file_")]
    files = [fact for fact in section.facts if fact.item.startswith("file_")]

    rows: List[List[Any]] = [[_p("Item", styles["head"]), _p("Value", styles["head"])]]
    for fact in summary:
        rows.append([_p(fact.label or fact.item, styles["cell"], sec), _p(_cell_text(fact), styles["cell"], sec)])
    story: List[Any] = [_table(rows, COLUMNS["summary"])]

    if files:
        names: List[str] = []
        for fact in files:
            if fact.label not in names:
                names.append(str(fact.label))
        file_rows: List[List[Any]] = [
            [
                _p("File", styles["head"]),
                _p("Outcome", styles["head"]),
                _p("Imported", styles["head"]),
                _p("Skipped", styles["head"]),
            ]
        ]
        for name in names:
            outcome = next((f for f in files if f.label == name and f.item == "file_outcome"), None)
            imported = next((f for f in files if f.label == name and f.item == "file_rows_imported"), None)
            skipped = next((f for f in files if f.label == name and f.item == "file_rows_skipped"), None)
            file_rows.append(
                [
                    _p(name, styles["cell"], sec),
                    _p((outcome.value if outcome else "") or "", styles["cell"], sec),
                    _p(imported.value if imported else 0, styles["cell"]),
                    _p(skipped.value if skipped else 0, styles["cell"]),
                ]
            )
        story.extend([Spacer(1, 4 * mm), _table(file_rows, COLUMNS["files"])])
    return story


def _theme_story(section: ReportSection, styles: Dict[str, ParagraphStyle]) -> List[Any]:
    sec = section.key
    rows: List[List[Any]] = [
        [
            _p("#", styles["head"]),
            _p("Theme", styles["head"]),
            _p("Mentions", styles["head"]),
            _p("Category", styles["head"]),
            _p("Intensity", styles["head"]),
        ]
    ]
    for rank, fact in enumerate(section.facts, start=1):
        note = fact.note or ""
        category = next((part.split("=", 1)[1] for part in note.split(";") if part.strip().startswith("category=")), "")
        intensity = next(
            (part.split("=", 1)[1] for part in note.split(";") if part.strip().startswith("mean_intensity=")),
            "",
        )
        rows.append(
            [
                _p(rank, styles["cell"]),
                _p(fact.label or "", styles["cell"], sec),
                _p(fact.value, styles["cell"], sec),
                _p(category, styles["cell"], sec),
                _p(intensity, styles["cell"], sec),
            ]
        )
    return [_table(rows, COLUMNS[section.key])]


def _recommendation_story(section: ReportSection, styles: Dict[str, ParagraphStyle]) -> List[Any]:
    sec = section.key
    rows: List[List[Any]] = [
        [
            _p("#", styles["head"]),
            _p("Theme", styles["head"]),
            _p("Action", styles["head"]),
            _p("Evidence", styles["head"]),
        ]
    ]
    for rank, fact in enumerate(section.facts, start=1):
        rows.append(
            [
                _p(rank, styles["cell"]),
                _p(fact.label or "", styles["cell"], sec),
                _p(fact.value or "", styles["cell"], sec),
                _p(fact.note or "", styles["cell"], sec),
            ]
        )
    return [_table(rows, COLUMNS["recommendations"])]


def _trend_story(section: ReportSection, styles: Dict[str, ParagraphStyle]) -> List[Any]:
    sec = section.key
    rows: List[List[Any]] = [
        [
            _p("Theme", styles["head"]),
            _p("Direction", styles["head"]),
            _p("Change", styles["head"]),
            _p("Computed", styles["head"]),
        ]
    ]
    for fact in section.facts:
        note = fact.note or ""
        direction = next((part.split("=", 1)[1] for part in note.split(";") if part.strip().startswith("direction=")), "")
        computed = next((part.split("=", 1)[1] for part in note.split(";") if part.strip().startswith("computed_at=")), "")
        rows.append(
            [
                _p(fact.label or "", styles["cell"], sec),
                _p(direction, styles["cell"], sec),
                _p(_cell_text(fact), styles["cell"], sec),
                _p(computed, styles["cell"], sec),
            ]
        )
    return [_table(rows, COLUMNS["trends"])]


def _satisfaction_story(section: ReportSection, styles: Dict[str, ParagraphStyle]) -> List[Any]:
    sec = section.key
    rows: List[List[Any]] = [
        [
            _p("Figure", styles["head"]),
            _p("Value", styles["head"]),
            _p("Derivation", styles["head"]),
        ]
    ]
    note_fact = None
    for fact in section.facts:
        if fact.item == "satisfaction_note":
            note_fact = fact
            continue
        rows.append(
            [
                _p(fact.label or fact.item, styles["cell"], sec),
                _p(_cell_text(fact), styles["cell"], sec),
                _p(fact.note or "", styles["note"], sec),
            ]
        )
    story: List[Any] = [_table(rows, COLUMNS["satisfaction"])]
    if note_fact is not None:
        story.extend([Spacer(1, 3 * mm), _p(note_fact.note or "", styles["note"], sec)])
    return story


def render(facts: ReportRunFacts, subtitle_run_window: str = "") -> bytes:
    """Compose the whole document and return its bytes."""
    _register_fonts()
    _SUBSTITUTIONS.set({})
    styles = _styles()
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"Customer feedback report - {facts.run_id}",
        author=facts.workspace_name,
    )

    story: List[Any] = [
        _p(facts.workspace_name, styles["title"]),
        _p("Customer feedback report", styles["subtitle"]),
        Spacer(1, 2 * mm),
        _p(STANDING_NOTE, styles["caption"]),
        _p(subtitle_run_window, styles["caption"]),
        Spacer(1, 5 * mm),
    ]

    builders = {
        "summary": _summary_story,
        "satisfaction": _satisfaction_story,
        "loved": _theme_story,
        "complained": _theme_story,
        "recommendations": _recommendation_story,
        "trends": _trend_story,
    }
    for section in facts.sections:
        story.append(_p(section.title, styles["heading"]))
        if section.empty_case is not None:
            story.append(_p(section.empty_case, styles["empty"]))
        else:
            story.extend(builders[section.key](section, styles))
        story.append(Spacer(1, 5 * mm))

    document.build(story, onFirstPage=_footer(facts), onLaterPages=_footer(facts))
    for section_key, count in _SUBSTITUTIONS.get().items():
        # A section name and a count: never the character (NFR12.31).
        logger.info("[report] outcome=glyphs section=%s count=%d", section_key, count)
    return buffer.getvalue()


def _footer(facts: ReportRunFacts):
    """`report <run8> · <slug>` and the proxy sentence on every page (BR11.15)."""

    def draw(canvas: Any, doc: Any) -> None:
        canvas.saveState()
        canvas.setFont("Vera", 7.5)
        left = f"report {facts.run8} · {facts.workspace_slug or 'workspace'}"
        canvas.drawString(18 * mm, 10 * mm, left)
        canvas.drawCentredString(A4[0] / 2, 10 * mm, PROXY_FOOTER)
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"page {doc.page}")
        canvas.restoreState()

    return draw
