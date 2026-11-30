# Logical Components — u2-public-form

Requirements: the components below carry NFR10.1–NFR10.42 collectively; each row in
"Logical Components" names the requirement it serves.

**Upstream:** `nfr-requirements/*` (NFR-S1–S15, NFR-P1–P6, NFR-RL1–RL8, NFR-O1–O8), `functional-design/functional-spec.md` (WF6), `inception/contract-design/contract-summary.md` (C2)

Seven components, all inside one router module and one SQL function. The split is
by *decision*, not by layer: each component owns exactly one judgement, and the
order they run in is the order of enforcement the rules fix.

```mermaid
flowchart TB
    R[PublicRoute<br/>POST /api/public/:slug/feedback] --> D[DoorResolver<br/>slug, 64-bit, allow flag]
    D --> G[RequestGate<br/>body cap, metering, sweep]
    G --> K[CallerKeyResolver<br/>network key]
    G --> V[SubmissionValidator<br/>length, email, masked-form guard]
    V --> A[AdmissionService<br/>one RPC call]
    K --> A
    D --> A
    A --> Q[[public_submission_attempt<br/>Postgres function]]
    A --> X[AcknowledgementBuilder<br/>201 or 429 + Retry-After]
    H[PublicFormHealthProbe<br/>/health fragment] -.-> G
```

A text fallback: the route resolves the slug first, so a metered row can name it; the RequestGate then caps and meters the request and
sweep expired rows; the DoorResolver resolves the slug and its flag; the
CallerKeyResolver derives the network key; the SubmissionValidator checks message,
email and masked-form safety; the AdmissionService makes one call to the Postgres
function; the AcknowledgementBuilder writes the one body and the wait.

| Component | Owns | Must never |
|---|---|---|
| `PublicRoute` | The HTTP shape: path, method, status codes, `Retry-After`, CORS exposure | Read a workspace row beyond the slug and its flag; return anything but the acknowledgement |
| `RequestGate` | The 32 KB body ceiling as a **pure ASGI middleware** ahead of the routers (NFR-S13), and the per-network request budget spent **before** validation via `public_request_gate` (NFR-S7), including the 10-second-bounded sweep (NFR-SC1) | Buffer a body it means to refuse; run inside a route or a `Depends`, which would be too late; run the sweep only on the admitted path |
| `DoorResolver` | Turning a slug into `(workspace_id, door_open)`; the 404 shape for unknown, closed, and under-64-bit alike | Reveal which of the three it was |
| `CallerKeyResolver` | `sha256(salt + network)`, IPv6 → /64, IPv4 → exact; the trust rule for `X-Forwarded-For` | Take a caller-supplied value into the key; log the address or its hash |
| `SubmissionValidator` | Message 1..MAX, email parse + 320, rating dropped not refused, masked-form safety (NFR-S5) | Accept a message the analysis would refuse; 400 on an out-of-range rating |
| `AdmissionService` | The single RPC call and the mapping of its answer to `accepted` / `rate_limited(seconds)` | Write a record or an event itself; do two round trips where one transaction is required |
| `AcknowledgementBuilder` | `201 {"status":"accepted"}`; `429` with the wait in the body and in `Retry-After` | Include an id, a count, a workspace name or a theme |

## Why not fewer components

`RequestGate` and `SubmissionValidator` are separate because the gate must run
**before** the work the validator does — that ordering is NFR-S7's whole content.
Folding them would make the metering a step someone can reorder.

`DoorResolver` and `AdmissionService` are separate because the door's three 404
cases must be indistinguishable, and the admission must be one transaction with no
Python code between its statements.

## What lives outside this Unit and is not duplicated here

| Need | Owner | Contract |
|---|---|---|
| Escaping the stored message on screen | U5 | C9 |
| Neutralising a formula-leading CSV value on export | U4 | C6/D5 |
| The record's shape | U1 | C5 |
| Deleting the workspace and cascading the events | U1 | C6 |
