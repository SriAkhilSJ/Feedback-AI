# Units Generation — Plan and Questions

## Q1. [Architect] How should the eight components be grouped into Units?

A Unit is what gets built and released together. The team's affirmed walking skeleton means the first Unit has to be a working slice, not a layer.

- A. By vertical slice — each Unit delivers one capability end to end (workspace foundation, feedback-to-dashboard, public form, reports and export, web shell)
- B. By component — one Unit per domain component (eight Units)
- C. By deployment target — a backend Unit and a frontend Unit
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. By vertical slice — each Unit delivers one capability end to end (workspace foundation, feedback-to-dashboard, public form, reports and export, web shell)

## Q2. [Architect] What is the deployment model per Unit?

- A. One backend service Unit set plus one frontend Unit, deployed separately (Render API, Vercel SPA)
- B. Everything in one deployable
- C. Backend split into independent services, frontend separate
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. One backend service Unit set plus one frontend Unit, deployed separately (Render API, Vercel SPA)

## Consolidated Summary Confirmation

- Units are vertical slices: a workspace foundation, a feedback-to-dashboard slice, the public form, reports and export, and the web shell.
- The backend Units deploy together to Render and the web shell deploys to Vercel.
- Dependencies form an acyclic DAG, and the first Unit is a working slice rather than a layer.

- Looks correct
- Request changes

[Answer]: Looks correct
