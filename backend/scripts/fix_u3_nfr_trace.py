"""Replace the fabricated AC7.* coverage rows in one traceability file.

The reviewer found that U3's NFR traceability cites AC7.1.x / AC7.2.x, which do not
exist, while omitting the four real criteria under US1.6. This rewrites only those
rows, keeping every other entry untouched, and prints what it changed.
"""

import json
import pathlib

PATH = pathlib.Path(
    "aidlc/spaces/default/intents/261128-feedback-mvp/"
    "construction/u3-team-and-data/nfr-requirements/traceability.json"
)

REPLACEMENTS = {
    "AC1.6.1": "performance-requirements.md > the export's shape; security-requirements.md > the eight columns and the neutraliser (owner or admin only)",
    "AC1.6.2": "reliability-requirements.md > NFR-RL1 and NFR-RL2 (one delete, the cascade, the failed delete)",
    "AC1.6.3": "security-requirements.md > NFR-S1–NFR-S3 (a member is refused export and delete)",
    "AC1.6.4": "security-requirements.md > NFR-S3 (an admin's delete is refused with a visible message)",
}


def main() -> None:
    data = json.loads(PATH.read_text(encoding="utf-8"))
    coverage = data.get("coverage", [])
    removed = [row["id"] for row in coverage if str(row.get("id", "")).startswith("AC7.")]
    data["coverage"] = [row for row in coverage if not str(row.get("id", "")).startswith("AC7.")]

    present = {row["id"] for row in data["coverage"]}
    added = []
    for ac_id, target in REPLACEMENTS.items():
        if ac_id not in present:
            data["coverage"].append({"id": ac_id, "status": "OK", "target": target})
            added.append(ac_id)

    upstream = data.get("upstream_ids", [])
    dropped = [i for i in upstream if str(i).startswith("AC7.")]
    data["upstream_ids"] = [i for i in upstream if not str(i).startswith("AC7.")]
    for ac_id in REPLACEMENTS:
        if ac_id not in data["upstream_ids"]:
            data["upstream_ids"].append(ac_id)

    data.setdefault("corrections", []).append(
        {
            "id": "X1",
            "what": (
                "The first revision cited AC7.1.1–AC7.1.3 and AC7.2.1–AC7.2.3, which do not "
                "exist in stories.md, and omitted AC1.6.1–AC1.6.4, which do. Replaced."
            ),
            "from": "review-01 R-01",
        }
    )

    PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("removed AC7 ids:", removed or "none")
    print("dropped from upstream:", dropped or "none")
    print("added:", added or "none")
    print("upstream now:", len(data["upstream_ids"]), "coverage now:", len(data["coverage"]))


if __name__ == "__main__":
    main()
