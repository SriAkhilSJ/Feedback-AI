# NFR Design — Questions (u1-walking-slice)

## Q1. [Architect] How should the analysis call be guarded when the provider is slow or failing?

The provider is the only external dependency on the critical path, and the free host gives one worker.

- A. A timeout plus one retry with backoff, and a circuit that refuses runs for a few minutes after repeated failures
- B. A timeout plus one retry only, with each run failing on its own
- C. A timeout with no retry — a failed run is retried only when the person presses Run analysis
- D. Not yet decided
- X. Other (please specify)

[Answer]: B. A timeout plus one retry only, with each run failing on its own

## Q2. [DevSecOps] Where should the workspace filter be enforced?

Tenant isolation is the one rule that cannot be forgotten, and the database can enforce part of it.

- A. In the query layer only, with one shared helper every read goes through
- B. In the query layer plus row-level security in the database as a second fence
- C. In the database only, relying on policies
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. In the query layer only, with one shared helper every read goes through

## Consolidated Summary Confirmation

- The provider call is guarded by a timeout and one retry with backoff; there is no circuit breaker, so a failing provider fails the run rather than blocking later runs.
- The workspace filter lives in the query layer behind one shared helper that every read and write goes through; no row-level policy is relied on as the fence.
- Reference-data reads the helper cannot express go through the same module, so the filter is in one place.

- Looks correct
- Request changes

[Answer]: Looks correct
