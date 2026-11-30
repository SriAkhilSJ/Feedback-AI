"""Correct the acceptance-criteria mapping in U3's two traceability files.

The reviewer's R-16 was right: AC1.3.1-AC1.3.9 are US1.3, "choose a folder and run
the analysis", and AC1.4.4 is US1.4, "see what the run did". Neither is a role or
membership criterion. The role criteria are AC1.2.1-AC1.2.5 under US1.2, and two of
those are the invite story this Unit defers.
"""

import json
import pathlib

ROOT = pathlib.Path("aidlc/spaces/default/intents/261128-feedback-mvp/construction/u3-team-and-data")

WRONG = [f"AC1.3.{n}" for n in range(1, 10)] + ["AC1.4.4"]

RIGHT = {
    "AC1.2.1": ("Deferred", "US1.2's invite criterion; the invite capability is deferred (S1), so the admin role it creates is unreachable in v1"),
    "AC1.2.2": ("Deferred", "US1.2's duplicate-invite criterion; deferred with invites (S1)"),
    "AC1.2.3": ("N/A", "the read-only Team screen for a member is U5's surface; the API refusal it relies on is BR10.2"),
    "AC1.2.4": ("N/A", "an admin seeing the invite form and Run analysis is U5's surface; the capability is BR10.2"),
    "AC1.2.5": ("N/A", "a member reading dashboards, feedback and reports is U1's and U5's; this Unit adds no read path"),
}


def fix(path: pathlib.Path, coverage_target: str) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    removed = [i for i in data.get("upstream_ids", []) if i in WRONG]
    data["upstream_ids"] = [i for i in data.get("upstream_ids", []) if i not in WRONG]
    data["coverage"] = [row for row in data.get("coverage", []) if row.get("id") not in WRONG]

    present = {row.get("id") for row in data["coverage"]}
    added = []
    for ac_id, (status, reason) in RIGHT.items():
        if ac_id not in data["upstream_ids"]:
            data["upstream_ids"].append(ac_id)
        if ac_id not in present:
            data["coverage"].append(
                {"id": ac_id, "status": status, "target": f"{reason} — {coverage_target}"}
            )
            added.append(ac_id)

    data.setdefault("corrections", []).append(
        {
            "id": "X2",
            "what": (
                "AC1.3.1–AC1.3.9 and AC1.4.4 were mapped to role and membership rules. "
                "US1.3 is folder choice and US1.4 is what a run did; the role criteria are "
                "AC1.2.1–AC1.2.5, two of which are the invite story this Unit defers."
            ),
            "from": "review-02 R-16",
        }
    )
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{path.parent.name}/{path.name}: removed {len(removed)} wrong ids, added {added}")


def main() -> None:
    fix(
        ROOT / "functional-design" / "traceability.json",
        "rules.md > BR10.1–BR10.5",
    )
    fix(
        ROOT / "nfr-requirements" / "traceability.json",
        "security-requirements.md > NFR-S1–NFR-S3",
    )


if __name__ == "__main__":
    main()
