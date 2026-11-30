"""Finish the export-order correction in the two files the first pass missed."""

import pathlib

ROOT = pathlib.Path("aidlc/spaces/default/intents/261128-feedback-mvp/construction/u3-team-and-data/nfr-requirements")

PERF_OLD = "NULL — so a cursor over `(submitted_at DESC, id DESC)` either skips a page when a"
PERF_NEW = "NULL — so a cursor over `submitted_at` either skips a page when a"

TS_OLD_ORDER = "Keyset pagination on a **total** order: `ORDER BY submitted_at DESC, id DESC`"
TS_NEW_ORDER = "Keyset pagination on a **total** order: `ORDER BY id ASC`"

TS_OLD_HAZARD = (
    "the cursor's timestamp must be written with a `Z` suffix and must contain no `,` or `(`, "
    "because the filter is expressed in PostgREST's `or=(…)` grammar where commas and parentheses "
    "are structural and a `+00:00` offset arrives as a space"
)
TS_NEW_HAZARD = (
    "the cursor is a record id, a hex string: no comma, no parenthesis, no timezone offset, so the "
    "PostgREST `or=(…)` grammar cannot be broken by it"
)


def main() -> None:
    perf = ROOT / "performance-requirements.md"
    text = perf.read_text(encoding="utf-8").replace(PERF_OLD, PERF_NEW)
    perf.write_text(text, encoding="utf-8")

    ts = ROOT / "tech-stack-decisions.md"
    text = ts.read_text(encoding="utf-8")
    text = text.replace(TS_OLD_ORDER, TS_NEW_ORDER).replace(TS_OLD_HAZARD, TS_NEW_HAZARD)
    text = text.replace("idx_feedback_records_workspace_submitted_at_id", "idx_feedback_records_workspace_id")
    ts.write_text(text, encoding="utf-8")

    leftovers = []
    for path in sorted(ROOT.glob("*.md")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if "ORDER BY submitted_at" in line or "submitted_at DESC, id DESC" in line:
                leftovers.append(f"{path.name}:{number}")
    print("remaining statements of the old order:", leftovers or "none")

    with_id_order = [
        path.name for path in sorted(ROOT.glob("*.md")) if "id ASC" in path.read_text(encoding="utf-8")
    ]
    print("files stating `id ASC`:", with_id_order)


if __name__ == "__main__":
    main()
