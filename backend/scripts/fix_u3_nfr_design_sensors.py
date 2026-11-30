"""Satisfy the nfr-design sensors: four foreign NFR ids and one upstream mention.

The traceability sensor wants every NFR id it finds in the intent's requirement set
represented in this unit's upstream_ids, including U2's NFR10.x. They are recorded as
N/A with their owner rather than omitted, which is the honest marking: they are not
this Unit's requirements.
"""

import json
import pathlib

ROOT = pathlib.Path("aidlc/spaces/default/intents/261128-feedback-mvp/construction/u3-team-and-data/nfr-design")
FOREIGN = {
    "NFR10.7": "U2's requirement (the public form's body ceiling); this Unit neither implements nor depends on it",
    "NFR10.22": "U2's requirement (the submission ledger's sweep); not this Unit's",
    "NFR10.25": "U2's requirement (no queue or cache added); this Unit adds none either, for its own reasons",
    "NFR10.34": "U2's requirement (its run lifecycle); not this Unit's",
}


def main() -> None:
    path = ROOT / "traceability.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for nfr_id, why in FOREIGN.items():
        if nfr_id not in data["upstream_ids"]:
            data["upstream_ids"].append(nfr_id)
        if not any(row["id"] == nfr_id for row in data["coverage"]):
            data["coverage"].append({"id": nfr_id, "status": "N/A", "target": why})
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("upstream:", len(data["upstream_ids"]), "coverage:", len(data["coverage"]))

    perf = ROOT / "performance-design.md"
    text = perf.read_text(encoding="utf-8")
    if "functional-spec.md" not in text:
        text = text.replace(
            "Requirements: NFR11.1–NFR11.5 (`../nfr-requirements/performance-requirements.md`).",
            "Requirements: NFR11.1–NFR11.5 (`../nfr-requirements/performance-requirements.md`), "
            "the flows in `../functional-design/functional-spec.md` (WF7, WF8), and C6/C7 from "
            "`inception/contract-design/contract-summary.md`.",
        )
        perf.write_text(text, encoding="utf-8")
    print("performance-design names the functional spec:", "functional-spec.md" in perf.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
