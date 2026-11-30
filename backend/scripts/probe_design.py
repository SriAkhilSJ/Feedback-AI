"""Check one unit's functional-design artifacts against the house rules.

Prints counts only: rule ids, missing violation clauses, section headings, and
whether a text fallback follows each mermaid block. Never rewrites anything.
"""

import json
import pathlib
import re
import sys

import yaml


def main() -> None:
    folder = pathlib.Path(sys.argv[1])
    rules_text = (folder / "rules.md").read_text(encoding="utf-8")
    match = re.search(r"```yaml\n(.*?)```", rules_text, re.S)
    if not match:
        print("rules.md: no yaml block")
        return
    parsed = yaml.safe_load(match.group(1))
    rules = parsed.get("rules", [])
    missing = [rule.get("id") for rule in rules if not rule.get("violation")]
    print(f"rules: {len(rules)} ({rules[0]['id']} .. {rules[-1]['id']})")
    print("without violation:", missing or "none")

    spec = (folder / "functional-spec.md").read_text(encoding="utf-8")
    print("mermaid blocks:", spec.count("```mermaid"))
    print("text fallbacks:", spec.lower().count("text fallback"))
    print("has ## Sources:", "## Sources" in spec)
    print("has ## Scope:", "## Scope" in spec)
    headings = re.findall(r"^#{2,3} .+$", spec, re.M)
    print("headings:", len(headings))

    trace = json.loads((folder / "traceability.json").read_text(encoding="utf-8"))
    upstream = set(trace.get("upstream_ids", []))
    covered = {row.get("id") for row in trace.get("coverage", [])}
    print("traceability: upstream", len(upstream), "covered", len(covered))
    print("uncovered:", sorted(upstream - covered) or "none")
    print("extra:", sorted(covered - upstream) or "none")


if __name__ == "__main__":
    main()
