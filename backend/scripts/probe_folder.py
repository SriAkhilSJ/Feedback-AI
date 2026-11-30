"""Check a folder against the real intake rules before a person runs it.

Prints what the importer will do with each file: readable or not, usable rows,
skipped rows and detected columns. Never prints a row's text.
"""

import argparse
from pathlib import Path

from app.services.intake import dedupe_key, describe_folder, parse_csv


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    args = parser.parse_args()

    folder = Path(args.folder)
    files = [(entry.name, entry.read_bytes()) for entry in sorted(folder.iterdir()) if entry.is_file()]

    described = describe_folder(files)
    print("folder state:", described["state"])
    print("folder message:", described["message"])
    if described.get("unreadable"):
        print("unreadable:", ", ".join(described["unreadable"]))
    print()

    total_rows = total_skipped = 0
    seen = {}
    for name, content in files:
        if not name.lower().endswith(".csv"):
            continue
        parsed = parse_csv(name, content)
        if not parsed.readable:
            print(f"{name}: UNREADABLE - {parsed.reason}")
            continue
        columns = parsed.columns
        print(
            f"{name}: rows={len(parsed.rows)} skipped={parsed.skipped} "
            f"text={columns.text!r} date={columns.date!r} "
            f"rating={columns.rating!r} name={columns.name!r}"
        )
        total_rows += len(parsed.rows)
        total_skipped += parsed.skipped
        for row in parsed.rows:
            key = dedupe_key("ws-check", row.text, row.submitted_at, name, row.source_row, row.date_was_missing)
            seen.setdefault(key, []).append(name)

    duplicates = {key: names for key, names in seen.items() if len(names) > 1}
    print()
    print("usable records:", total_rows)
    print("rows skipped inside readable files:", total_skipped)
    print("duplicate records across files:", sum(len(names) - 1 for names in duplicates.values()))
    for names in duplicates.values():
        print("  duplicate in:", ", ".join(names))


if __name__ == "__main__":
    main()
