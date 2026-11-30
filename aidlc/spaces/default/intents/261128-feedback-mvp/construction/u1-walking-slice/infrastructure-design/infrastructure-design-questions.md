# Infrastructure Design — Questions (u1-walking-slice)

## Q1. [Platform] Where does this Unit's API run in v1?

The repository already declares a Render web service and a Vercel SPA.

- A. Keep the existing two-host setup: Render for the API, Vercel for the SPA, Supabase for Postgres and Auth
- B. Move everything to one host
- C. Add a container platform for the API
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. Keep the existing two-host setup: Render for the API, Vercel for the SPA, Supabase for Postgres and Auth

## Q2. [Pipeline] How much pipeline does this Unit get now?

The plan has a dedicated `ci-pipeline` stage later, so this decides whether the first Bolt ships its own automation.

- A. A minimal check on push — the existing `check.ps1` plus the new tests — and let the later `ci-pipeline` stage build the full pipeline
- B. Build the full pipeline now
- C. No automation yet; the check runs by hand
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. A minimal check on push — the existing `check.ps1` plus the new tests — and let the later `ci-pipeline` stage build the full pipeline

## Consolidated Summary Confirmation

- The API stays on Render, the SPA on Vercel, and Postgres and Auth on Supabase — the two-host setup the repository already declares.
- This Bolt gets a minimal check on push running the existing lint, the backend compile and the new tests; the full pipeline is the later `ci-pipeline` stage.
- No new infrastructure is introduced: no container platform, no queue, no metrics stack.

- Looks correct
- Request changes

[Answer]: Looks correct
