# Risk and Sequencing Rationale

**Stage:** Delivery Planning · **Date:** 2026-11-28
**Upstream:** `inception/requirements-analysis/requirements.md`, `inception/units-generation/unit-of-work-dependency.md`, `ideation/feasibility/raid-log.md`, `inception/practices-discovery/team-practices.md`

A **Bolt** is one build pass over a piece of the work, ending in something that runs. This file explains why the Bolts are ordered the way they are.

## Heuristic used

**Walking-skeleton-first, with risk-first inside the slice.** Silently, this is also a value-first argument: the slice is the only thing that can be demonstrated.

A formal WSJF score was not used. Its three inputs — user-business value, time criticality and risk reduction — are all maximal for the first Bolt here, and its job size is fixed at one Unit, so a scored table would rank the same order the DAG already forces. Recording that is more honest than inventing numbers.

## Why the slice is first

1. **The repository has never been verified end to end.** A friend's report is the only evidence it runs. Any later Bolt built on an unverified base inherits its defects, and the deadline leaves no room for a late discovery.
2. **The slice contains the risks, not the easy part.** It carries the model call, the masking rule, the tenant scope and the real store of record. Building it first means the three checks the feasibility stage flagged are exercised on day one, not on the last hour.
3. **Nothing later can be demonstrated without it.** Bolts 2–4 add surfaces around the dashboard; Bolt 5 wraps them in a shell. Each needs the slice's data path to show anything at all.
4. **The team affirmed it.** `team.md` records the walking skeleton as the person's own instruction, with the first slice specified as sign in → choose a folder → run → both views → download a report.

## Why the rest follow in DAG order

Bolts 2, 3 and 4 share one prerequisite — the slice — and nothing between them. Any order among them works. They are sequenced public form → team and data → reports because:

- the public form closes the only unauthenticated hole, so the isolation story is complete before roles are added on top of it;
- team and data makes the role differences real, which the report's permission check then reuses;
- reports read from the other three, so it is the natural last backend Bolt.

Bolt 5 is last because every screen it finishes calls at least one of the four.

## Risks carried into Construction

| Risk | Where it bites | Mitigation in the plan |
|---|---|---|
| The app does not start cleanly | Bolt 1, first hour | run the walkthrough before writing anything new |
| Model key or credit missing | Bolt 1, analysis step | check one live call before wiring the UI to it |
| Tenant isolation unproven | Bolt 1, then Bolt 3 | two workspaces, two sessions, one query that must return nothing |
| Masking bypassed by a new path | Bolt 1, re-checked in Bolt 2 | masking lives in TextAnalysis, the only provider caller |
| 80% floor unreachable today | every Bolt's checkpoint | instrumentation arrives with the first tests; the floor is raised at Build and Test, not waived |
| Two CSVs conflated | Bolt 4 | one component, two documents, distinct columns |

## Deviation from topological order

None. The sequence is a valid topological order of the Unit DAG, so no justification for a deviation is needed.
