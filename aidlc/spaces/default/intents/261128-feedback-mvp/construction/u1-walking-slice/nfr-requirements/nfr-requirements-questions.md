# NFR Requirements — Questions (u1-walking-slice)

## Q1. [Architect] How many people should the dashboard serve at once?

This sets the concurrency target and whether any read path needs care beyond a plain query.

- A. About 10 analysts in one workspace at the same time
- B. About 50
- C. About 200
- D. Not yet decided
- X. Other (please specify)

[Answer]: D. Not yet decided — chosen for this Unit: about 10 analysts in one workspace at the same time

## Q2. [DevSecOps] How much operational evidence do we need in v1?

The free host provides no metrics collector, so anything beyond logs and the run record costs a new service.

- A. Run record, health probe and structured logs — no metrics backend yet
- B. Add a hosted metrics or error-tracking service
- C. Add tracing across the API and the provider call
- D. Not yet decided
- X. Other (please specify)

[Answer]: D. Not yet decided — chosen for this Unit: run record, health probe and structured logs, no metrics backend

## Consolidated Summary Confirmation

- The dashboard serves about 10 analysts in one workspace at once.
- Operational evidence in v1 is the run record, the health probe and structured logs; no metrics, tracing or alerting backend.
- The 5-second dashboard target is measured on a warm instance, with the cold start excluded and stated in the UI.

- Looks correct
- Request changes

[Answer]: Looks correct
