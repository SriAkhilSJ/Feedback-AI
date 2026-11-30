"""Renderers: one fact list, two formats (BR11.8, BR11.11, BR11.16)."""

import csv
import io

from reportlab.platypus import Paragraph

from app.core.session import Session
from app.services.reports import compose, render_csv, render_pdf


def _session():
    return Session(
        user_id="u1",
        email="owner@alpha.test",
        workspace_id="ws-a",
        workspace_slug="alpha-coffee",
        workspace_name="Alpha Coffee",
        role="owner",
    )


def _payload(title="Slow checkout"):
    return {
        "runId": "run-1a2b3c4d5e6f7890",
        "startedAt": None,
        "finishedAt": None,
        "previousRunId": "run-0000aaaa1111bbbb",
        "metrics": {"csat": 62.5, "nps": 25.0, "sentiment": 0.1, "records": 8,
                    "positive": 5, "negative": 2, "neutral": 1,
                    "csatIsProxy": True, "npsIsProxy": True},
        "loved": [],
        "complained": [
            {"themeId": "thm-2", "title": title, "category": "Delivery",
             "polarity": "complained", "mentionCount": 3, "meanIntensity": 0.4244},
        ],
        "recommendations": [],
        "trends": [{"themeLabel": title, "direction": "down", "deltaPercent": -12.5,
                    "computedAt": "2026-01-01T00:05:00+00:00"}],
        "counts": {"filesRead": 1, "rowsImported": 8, "rowsSkipped": 0, "duplicatesSkipped": 0},
        "files": [],
        "empty": False,
        "message": None,
    }


def _facts(title="Slow checkout"):
    return compose.compose(_payload(title), _session(), threshold=2, record_count=1200)


def _csv_rows(title="Slow checkout"):
    text = "".join(render_csv.render(_facts(title)))
    return list(csv.reader(io.StringIO(text.lstrip("\ufeff")))), text


# --- the PDF ----------------------------------------------------------


def test_the_pdf_is_a_pdf():
    body = render_pdf.render(_facts())

    assert body.startswith(b"%PDF")
    assert len(body) > 2000


def test_a_theme_title_with_angle_brackets_survives():
    facts = _facts("reply to <support@example.com> please")

    assert render_pdf.render(facts).startswith(b"%PDF")


def test_an_unclosed_tag_does_not_break_the_render():
    body = render_pdf.render(_facts("<b>unclosed"))

    assert body.startswith(b"%PDF")


def test_the_escaper_is_the_only_thing_between_a_string_and_a_paragraph():
    paragraph = render_pdf._p("reply to <support@example.com> please", render_pdf._styles()["body"])

    assert isinstance(paragraph, Paragraph)
    assert "&lt;support@example.com&gt;" in paragraph.text


def test_a_long_cell_is_never_truncated_by_a_plain_string():
    """Every customer-derived cell goes through Paragraph, which wraps."""
    story = render_pdf._theme_story(_facts().by_key("complained"), render_pdf._styles())
    table = story[0]

    assert isinstance(table._cellvalues[1][1], Paragraph)


# --- the CSV ----------------------------------------------------------


def test_the_csv_starts_with_the_header_row():
    rows, _text = _csv_rows()

    assert rows[0] == list(render_csv.HEADER)


def test_the_csv_carries_a_row_per_fact():
    facts = _facts()
    rows, _text = _csv_rows()

    written = [row for row in rows[1:] if row[0] != ""]
    assert len(written) >= facts.fact_count


def test_a_negative_trend_is_a_number_not_text():
    rows, _text = _csv_rows()
    trend = next(row for row in rows if row[1] == "trend")

    # section, item, rank, label, value, unit, note
    assert trend[4] == "-12.5"
    assert not trend[4].startswith("'")


def test_a_formula_theme_is_neutralised_in_the_csv():
    _rows, text = _csv_rows("=SUM(A1:A9)")

    assert "'=SUM(A1:A9)" in text


def test_the_csv_never_contains_an_html_entity():
    _rows, text = _csv_rows("reply to <support@example.com> please")

    assert "&lt;" not in text and "&amp;" not in text
    assert "reply to <support@example.com> please" in text


def test_an_empty_section_writes_a_no_data_row():
    rows, _text = _csv_rows()
    loved = [row for row in rows if row[0] == "loved"]

    assert loved and loved[0][1] == "no_data"


def test_the_csv_has_a_bom_and_crlf():
    text = "".join(render_csv.render(_facts()))

    assert text.startswith("\ufeff")
    assert "\r\n" in text


def test_the_csv_streams_in_more_than_one_chunk():
    chunks = list(render_csv.render(_facts()))

    assert len(chunks) > 2


# --- both -------------------------------------------------------------


def test_both_formats_carry_the_same_workspace_and_run():
    facts = _facts()
    _rows, text = _csv_rows()

    assert facts.workspace_slug in text
    assert facts.run_id in text
    assert facts.run8 in render_pdf.render(facts).decode("latin-1", errors="ignore")


# --- the review's findings --------------------------------------------


def test_the_csv_has_no_duplicated_document_rows():
    """The summary facts already carry the document's identity; repeating them is a defect."""
    rows, _text = _csv_rows()
    run_rows = [row for row in rows if row[1] == "run_id"]

    assert len(run_rows) == 1


def test_every_csv_row_has_the_same_columns():
    rows, _text = _csv_rows()

    for row in rows:
        assert len(row) == len(render_csv.HEADER)
    summary = [row for row in rows[1:] if row[0] == "summary"]
    assert summary
    for row in summary:
        assert row[1] in {
            "document_type",
            "workspace",
            "workspace_slug",
            "run_id",
            "generated_at",
            "run_started_at",
            "run_finished_at",
            "files_read",
            "rows_imported",
            "rows_skipped",
            "duplicates_skipped",
            "records_analysed",
            "workspace_records",
            "feedback_date_from",
            "feedback_date_to",
            "file_outcome",
            "file_rows_imported",
            "file_rows_skipped",
        }, row


def test_a_recommendation_carries_its_rank_in_the_note():
    from app.services.reports import compose

    payload = _payload()
    payload["recommendations"] = [
        {"recommendationId": "rec-1", "themeId": "thm-2", "action": "Speed up checkout",
         "evidence": "3 mentions", "status": "open"}
    ]
    facts = compose.compose(payload, _session(), threshold=2)
    recommendation = facts.by_key("recommendations").facts[0]

    assert recommendation.rank == 1
    assert "rank=" not in (recommendation.note or "")

    csv_text = "".join(render_csv.render(facts))
    rows = list(csv.reader(io.StringIO(csv_text.lstrip("\ufeff"))))
    row = next(row for row in rows if row[1] == "recommendation")
    assert row[2] == "1"


def test_a_glyph_the_font_lacks_does_not_fail_the_download():
    body = render_pdf.render(_facts("日本語のテーマ"))

    assert body.startswith(b"%PDF")


def test_a_replaced_glyph_is_counted_by_section_and_never_logged(caplog):
    """BR11.13: the section and a count reach the log; the character never does."""
    import logging

    with caplog.at_level(logging.INFO, logger="app.services.reports.render_pdf"):
        body = render_pdf.render(_facts("தமிழ் theme"))

    assert body.startswith(b"%PDF")
    line = next(r.getMessage() for r in caplog.records if "outcome=glyphs" in r.getMessage())
    assert "section=complained" in line
    assert "count=" in line
    assert "தமிழ்" not in line
