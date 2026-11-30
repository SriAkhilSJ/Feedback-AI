"""Make U3's export order one thing everywhere: `id ASC`.

The design had four statements of the order and I changed one of them, so the
reviewer was right to keep R-02 open: `submitted_at` is nullable on
`feedback_records`, Postgres sorts NULLs first in a DESC order, and a cursor that
becomes NULL ends the stream on an empty page — a silently truncated file.

`id` is the primary key: non-null, unique, stable. One order, stated once per file,
and an index that matches it.
"""

import pathlib
import re

ROOT = pathlib.Path("aidlc/spaces/default/intents/261128-feedback-mvp/construction/u3-team-and-data/nfr-requirements")

REPLACEMENTS = [
    # the index, named after a sort key it no longer uses
    (
        "idx_feedback_records_workspace_submitted_at_id (workspace_id, submitted_at DESC, id DESC)",
        "idx_feedback_records_workspace_id (workspace_id, id)",
    ),
    (
        "ON public.feedback_records (workspace_id, submitted_at DESC, id DESC);",
        "ON public.feedback_records (workspace_id, id);",
    ),
    # the statements of the order
    ("`submitted_at DESC, id DESC`", "`id ASC`"),
    ("**`submitted_at DESC, id DESC`**", "**`id ASC`**"),
    ("ordered **`id ASC`**, each page", "ordered **`id ASC`**, each page"),
]


def main() -> None:
    changed = {}
    for path in sorted(ROOT.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        before = text
        for old, new in REPLACEMENTS:
            text = text.replace(old, new)
        if text != before:
            path.write_text(text, encoding="utf-8")
            changed[path.name] = before.count("submitted_at DESC, id DESC") - text.count("submitted_at DESC, id DESC")
    print("files changed:", changed or "none")

    leftover = []
    for path in sorted(ROOT.glob("*.md")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if "submitted_at DESC" in line and "R-02" not in line:
                leftover.append(f"{path.name}:{number}: {line.strip()[:90]}")
    print("remaining submitted_at DESC:", leftover or "none")

    trace = ROOT / "traceability.json"
    data = trace.read_text(encoding="utf-8")
    data = data.replace(
        "Keyset pagination on a total order (submitted_at DESC, id DESC)",
        "Keyset pagination on a total order (id ASC)",
    )
    trace.write_text(data, encoding="utf-8")
    print("traceability decision updated:", "id ASC" in data)


if __name__ == "__main__":
    main()
