"""The report CSV: one row per fact, the same facts the PDF prints (BR11.8, BR11.11).

Streams: a row is written and yielded, so memory is the fact list plus one row. The
BOM and CRLF match U3's records export, so both files open the same way in Excel.

`neutralise_for_export` is applied to **strings only**. It stringifies what it is
given, so a trend delta of -12.5 would become the text `'-12.5` — a number turned
into a formula-safe string, which is exactly what BR11.11 says must not happen.
"""

import csv
import io
from typing import Iterator, List

from app.core.csv_safety import neutralise_for_export
from app.services.reports.facts import ReportFact, ReportRunFacts

HEADER = ("section", "item", "rank", "label", "value", "unit", "note")


def _cell(value: object) -> object:
    """A string is neutralised; a number, a date and None are not."""
    if isinstance(value, str):
        return neutralise_for_export(value)
    return "" if value is None else value


def _row(section: str, fact: ReportFact) -> List[object]:
    return [
        section,
        fact.item,
        fact.rank if fact.rank is not None else "",
        _cell(fact.label) if fact.label is not None else "",
        _cell(fact.value),
        fact.unit or "",
        _cell(fact.note) if fact.note is not None else "",
    ]


def render(facts: ReportRunFacts) -> Iterator[str]:
    """Yield the CSV: BOM and header, the document's own rows, then every fact."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(HEADER)
    yield "\ufeff" + buffer.getvalue()

    for section in facts.sections:
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\r\n")
        if section.empty_case is not None:
            writer.writerow([section.key, "no_data", "", "", _cell(section.empty_case), "", ""])
        else:
            for fact in section.facts:
                writer.writerow(_row(section.key, fact))
        yield buffer.getvalue()
