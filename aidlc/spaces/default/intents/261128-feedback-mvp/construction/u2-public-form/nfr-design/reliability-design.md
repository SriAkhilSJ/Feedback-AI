# Reliability Design — u2-public-form

Requirements: NFR10.27–NFR10.34 (`../nfr-requirements/reliability-requirements.md`).

**Upstream:** `nfr-requirements/reliability-requirements.md` (NFR-RL1–RL8), `nfr-design/security-design.md`

## One transaction, one answer

| Outcome | Written | Answered | The visitor can safely retry because |
|---|---|---|---|
| Admitted | Event + record, committed | `201 {"status":"accepted"}` | The next identical message inside the window is suppressed, so a retry is at worst a no-op |
| Repeat inside the window | Nothing | `201 {"status":"accepted"}` | It already landed once |
| Window full | Nothing | `429` + the wait | The wait is the real expiry of a real row |
| Refused by validation | One `request` row (the gate) | `400` with the field | Nothing was consumed beyond one request unit |
| Refused before the door | One `request` row | `404` / `429` | No workspace slot was touched |
| Database unreachable | Nothing | `503` | No state changed |

There is no path that answers `201` and then loses the row: the acknowledgement is
built after the RPC returns, from its `outcome`.

## Status enumeration (NFR-RL4)

| Status | Source | Body |
|---|---|---|
| 201 | this route | `{"status":"accepted"}` only |
| 400 | this route | `detail.code`, `detail.message`, `detail.field` |
| 404 | this route | `detail.code`, `detail.message` |
| 413 | the body ceiling | `detail.code`, `detail.field=body` |
| 422 | pydantic, via `core/errors.py` | `detail` with the validation summary |
| 429 | this route | `detail.*` + the wait in `message` + `Retry-After` |
| 500 | `core/errors.py` unhandled | `detail.code`, `detail.message` |
| 503 | missing config, or the database | `detail.code`, `detail.message` |

Only `201` is not an error envelope, and it is the only successful response this
Unit has.

## Degradation order

1. Missing salt or trust setting → `503` before touching the database.
2. Database unreachable → `503`, nothing written.
3. RPC raises → `503`, transaction rolled back by Postgres.
4. Validation fails → `400`, no state change.

Each step refuses earlier and cheaper than the one below it.

## Restart and sleep

The window lives in Postgres, so a sleeping instance cannot hand out five more. The
only restart-sensitive thing is the **salt**: rotating it resets every window,
which is why `/health` names it and the deploy notes say not to rotate it casually.

## Cold start

The free instance takes ~30 s to wake. This Unit cannot shorten that, so the
contract carries it: the client timeout is 45 s (C2/C9, `D4`). A visitor who submits
during the wake gets either the answer or a timeout; in both cases a retry is safe
by the repeat rule, which is why the 45 s figure and the suppression rule are
designed together rather than separately.

## Cascade

`public_submission_events` is a child of `workspaces` with `ON DELETE CASCADE`. A
deleted workspace takes its rate-limit evidence with it; the global sweep already
keeps the residue small, and the cascade means deletion needs no Unit-2 code at all
(C6).
