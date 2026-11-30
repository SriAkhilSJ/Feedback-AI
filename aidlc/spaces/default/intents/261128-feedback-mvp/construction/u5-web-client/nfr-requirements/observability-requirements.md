# Observability Requirements — u5-web-client

**Upstream:** `../functional-design/functional-spec.md` (the five states, S3, S7),
`inception/requirements-analysis/requirements.md` (NFR4, NFR6),
`aidlc/spaces/default/memory/team.md` (Deployment > Post-deploy verification).

A browser cannot be watched the way a server can: there is no log stream to grep and no
dashboard to open. So this Unit's observability has one rule — **a failure a person can see
must be a failure a person can describe** — and two prohibitions.

| ID | Requirement | Target | Why |
|---|---|---|---|
| NFR13.29 | Every failure the person sees names the action and the status | The error state renders the API's sentence when it has one, and otherwise "<action> failed (<status>). Try again." — the action from a fixed list (`load the dashboard`, `save the role`, `delete the workspace`, `download the report`) | A person reporting "it didn't work" is unactionable; "delete the workspace failed (503)" is a bug report |
| NFR13.30 | The console carries no payloads and no personal data | `console.*` may carry an action and a status; never a record, a name, an email, a token or a response body | A console dump is a screenshot away from being shared, and the browser is on someone else's machine |
| NFR13.31 | No third-party analytics, error tracker or beacon | Zero external scripts beyond the app's own bundle | NFR4's "no personal data leaves" cannot survive an analytics tag reading the DOM |
| NFR13.32 | The report download says which state it is in | Three states — preparing, downloading, failed — each with its own sentence, and the failure keeps the button available | A download that silently does nothing is the classic "did the click work?" moment |
| NFR13.33 | A live run's progress is visible without being chatty | The bar and the counts update while the run streams; the screen states the run's stage in words | Progress is the client's half of the backend's SSE/poll; a person must be able to tell a slow run from a stuck one |
| NFR13.34 | The client cannot be the source of a support mystery | Every screen state is reachable from a URL or a control, and the app renders a not-found route rather than a blank page for an unknown path | "It went white" is the most expensive kind of report |

## What an operator can do without server access

| Question | Where the answer is |
|---|---|
| Did the API refuse, or did the client break? | the error sentence carries the status, and the API has its own log line for every refusal |
| Which action failed? | the fixed action list in NFR13.29 |
| Was it a cold start? | the cold-start sentence has its own words, and the request eventually succeeded or timed out at 60 s |
| Did a run stall? | the progress state names the stage; the server's run log has the same run id |

## No new instrumentation

No Sentry, no LogRocket, no custom beacon. The product's failure surface is the API's log, and
this Unit's contribution is to make the browser's half of that report legible.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.29 | NFR-O1 |
| NFR13.30 | NFR-O2 |
| NFR13.31 | NFR-O3 |
| NFR13.32 | NFR-O4 |
| NFR13.33 | NFR-O5 |
| NFR13.34 | NFR-O6 |

## Sources

- NFR4 and NFR6 from `inception/requirements-analysis/requirements.md`.
- The API's error envelope, which this Unit renders rather than replaces.
