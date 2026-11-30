"""The report's vocabulary: one composed fact list, two renderers (BR11.8).

A fact is the unit both formats agree on. The PDF prints a `Table` row per section
and the CSV writes one row per fact; neither derives from the other, so they cannot
disagree about what a section contains.

`value` is deliberately `Optional`: `None` is how "not measured" and "could not be
read" reach a renderer as a state rather than as a sentence someone has to parse
(BR11.7, NFR12.17).
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

SECTION_TITLES = {
    "summary": "1. Summary",
    "satisfaction": "2. Satisfaction (sentiment-derived)",
    "loved": "3. What customers loved",
    "complained": "4. What customers complained about",
    "recommendations": "5. Recommended actions",
    "trends": "6. Trends since the previous run",
}


@dataclass
class ReportFact:
    """One value in one section, with the item name that identifies it."""

    section: str
    item: str
    value: Any = None
    unit: Optional[str] = None
    label: Optional[str] = None
    note: Optional[str] = None
    #: The row's position in its section, where the design fixes one (BR11.9).
    rank: Optional[int] = None


@dataclass
class ReportSection:
    """A section's facts, plus the sentence to print instead when it has none.

    The invariant is `empty_case` is set exactly when `facts` is empty — one or the
    other, never both, never neither (BR11.3).
    """

    key: str
    facts: List[ReportFact] = field(default_factory=list)
    empty_case: Optional[str] = None

    @property
    def title(self) -> str:
        return SECTION_TITLES[self.key]


@dataclass
class ReportRunFacts:
    """Everything one document prints about one run, in section order."""

    workspace_name: str
    workspace_slug: str
    run_id: str
    generated_at: str
    sections: List[ReportSection] = field(default_factory=list)

    @property
    def run8(self) -> str:
        """The first eight hex characters of the run id, for a filename (NFR12.12)."""
        digits = "".join(ch for ch in self.run_id if ch in "0123456789abcdefABCDEF")
        return (digits or "00000000")[:8].lower()

    @property
    def fact_count(self) -> int:
        return sum(len(section.facts) for section in self.sections)

    def by_key(self, key: str) -> ReportSection:
        return next(section for section in self.sections if section.key == key)

    def metadata(self) -> Dict[str, Any]:
        """The header rows a CSV repeats and a PDF prints in section 1."""
        return {
            "document_type": "customer feedback report",
            "workspace": self.workspace_name,
            "workspace_slug": self.workspace_slug,
            "run_id": self.run_id,
            "generated_at": self.generated_at,
        }
