"""The one CSV neutraliser (BR10.8, NFR11.11, D5).

A spreadsheet executes a cell that begins with `=`, `+`, `-`, `@`, a tab or a
carriage return. The product shows customer-written text and exports it, so those
cells must be marked as text before a person opens the file.

One function, not two: U5 renders the same text and U2's public form stores the
same name, and two copies of a safety rule drift. `services/public_form.py`
imports and re-exports these names so its call sites and tests are unchanged
(NFR-S6).
"""

from typing import Any

FORMULA_LEADERS = ("=", "+", "-", "@", "\t", "\r")


def neutralise_for_export(value: Any) -> str:
    """Return ``value`` as a cell that a spreadsheet cannot execute.

    ``None`` becomes an empty cell rather than the string "None". A value that already
    begins with an apostrophe is left alone, so exporting twice cannot stack quotes,
    and a leader anywhere but the first character is untouched — this marks a cell, it
    does not rewrite prose.
    """
    if value is None:
        return ""
    text = str(value)
    if not text:
        return ""
    if text.startswith("'"):
        return text
    if text.startswith(FORMULA_LEADERS):
        return f"'{text}"
    return text
