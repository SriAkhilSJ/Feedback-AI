# Contract Design — Questions

## Q1. [Architect] How should the HTTP API be versioned?

The existing routes sit under `/api` with no version segment, and the SPA is the only consumer besides the public form.

- A. Keep `/api` unversioned for v1; add a version only when a breaking change is needed
- B. Introduce `/api/v1` now, before any consumer depends on it
- C. Version by header rather than by path
- D. Not yet decided
- X. Other (please specify)

[Answer]: D. Not yet decided — chosen for v1: keep `/api` unversioned and add a version segment only when a breaking change is needed

## Q2. [Architect] How should `GET /feedback` page through records?

A workspace can hold a few thousand records, and the analyst scrolls them.

- A. Offset paging — `?page=2&size=50`, simple and enough at this size
- B. Cursor paging — `?after=<id>&limit=50`, stable when records arrive during browsing
- C. No paging in v1 — return the workspace's records in one response
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. Offset paging — `?page=2&size=50`, simple and enough at this size

## Q3. [Architect] Is the PDF generated on demand or cached per run?

The report reflects the last completed run.

- A. Generated on demand at each download — simplest, slightly slower
- B. Generated once per completed run and reused until the next run
- C. Generated on demand and cached for a short time
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. Generated on demand at each download — simplest, slightly slower

## Q4. [DevSecOps] What identifies a submission's source for the rate limit?

The limit is five per source address per hour.

- A. The client IP from the request, trusting the proxy's forwarded header
- B. A signed cookie issued on first visit
- C. Both — IP first, cookie as a fallback when the IP is shared
- D. Not yet decided
- X. Other (please specify)

[Answer]: C. Both — IP first, cookie as a fallback when the IP is shared

## Q5. [Architect] How does the client learn a run has finished?

The run returns 202 immediately.

- A. Poll `GET /feedback/runs/{runId}` every few seconds
- B. Server-sent events push the status
- C. Websocket
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. Poll `GET /feedback/runs/{runId}` every few seconds

## Consolidated Summary Confirmation

- The HTTP API stays unversioned under `/api` for v1; a version segment is introduced only when a breaking change requires one.
- The SPA and the public form are the only HTTP consumers; every other boundary between Units is in-process, and deletion is a synchronous transaction rather than an event.
- Records page by offset; the PDF is generated on demand at each download; a run's progress is learned by polling.
- The public rate limit counts the client IP first and falls back to a signed cookie when the address is shared.
- Errors are explicit: 401 for an unauthenticated workspace-scoped call, 403 for a forbidden role action, 429 on the public form's sixth submission, and a surfaced failure with a retry when the analysis provider fails.

- Looks correct
- Request changes

[Answer]: Looks correct
