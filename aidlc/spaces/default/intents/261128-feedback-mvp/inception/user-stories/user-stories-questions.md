# User Stories — Plan and Questions

**Personas:** four, drawn from the requirements and the scan: the **workspace owner** (business lead who sets it up and judges the result), the **analyst** (staff member who reads the analysis day to day), the **feedback author** (a customer submitting through the public form), and the **platform operator** (the person who deploys and keeps it running — here, the same person as the owner).

**Format:** every story follows `As a [persona], I want [goal], so that [benefit]`, INVEST-checked, with Given/When/Then acceptance criteria carrying `AC{g}.{s}.{n}` IDs.

**Priorities:** MoSCoW. Everything the walkthrough needs is Must; nothing in the description may ship thin, so fewer Should/Could than usual.

**Breakdown:** by persona (Q1 B), with capability-step stories (Q2 C).

## Q1. [Product] How should the stories be grouped?

- A. By capability — one group per requirement group (FR1 auth, FR2 ingestion, … FR7 export and deletion)
- B. By persona — one group per role: owner, analyst, feedback author, operator
- C. By walkthrough step — sign in, choose folder, run, read the dashboard, download, submit via public form
- D. Not yet decided
- X. Other (please specify)

[Answer]: B. By persona — one group per role: owner, analyst, feedback author, operator

## Q2. [Product] How fine-grained should each story be?

- A. One story per sub-requirement — roughly 40 stories, each small and independently testable
- B. One story per capability — about seven stories, each large, with the sub-requirements as acceptance criteria
- C. A hybrid — one story per capability step, with acceptance criteria written per sub-requirement so nothing is lost
- D. Not yet decided
- X. Other (please specify)

[Answer]: C. A hybrid — one story per capability step, with acceptance criteria written per sub-requirement so nothing is lost

## Consolidated Summary Confirmation

- Stories are grouped by persona: workspace owner, analyst, feedback author, operator.
- Within each group, one story per capability step, with acceptance criteria written per sub-requirement so no requirement is lost.
- Four personas, with everything the walkthrough needs marked Must.

- Looks correct
- Request changes

[Answer]: Looks correct
