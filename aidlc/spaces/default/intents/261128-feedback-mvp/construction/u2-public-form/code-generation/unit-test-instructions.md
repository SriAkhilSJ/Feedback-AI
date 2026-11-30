# Unit Test Instructions — u2-public-form

## How this Unit's tests are shaped

The existing double (`backend/tests/support/fake_db.py`) answers queries; it cannot
execute `plpgsql`. So the suite is split, deliberately:

| Layer | Runs against | Proves | Runs in `check.ps1` |
|---|---|---|---|
| Unit | pure functions | the caller key, the validator, the ceiling arithmetic, the door's three 404s | yes |
| Contract | FastAPI `TestClient` with the **admission stubbed at the service boundary** | every status, every body, every header, every log outcome | yes |
| SQL | a real Postgres with 001–005 applied (`requires_test_db`) | the lock, the window, the sweep, the repeat rule, the grants | skipped unless the DB is present, and **reported unproven** when skipped |

A contract test that stubs the admission proves the route; it does not prove the
limit. Saying so is part of the test record.

## Fixtures to add (`backend/tests/conftest.py`)

| Fixture | Provides |
|---|---|
| `public_workspace` | a workspace with `allow_public_submissions: true` and a 16-hex slug |
| `closed_workspace` | the same, flag `false` |
| `weak_slug_workspace` | a 6-hex slug with the flag `true` |
| `checked_config` | `PUBLIC_RATE_LIMIT_SALT` (32 bytes), `TRUST_PROXY_HEADERS=1` set for the test |
| `stub_admission` | replaces `AdmissionService.admit` with a function returning a chosen outcome |
| `stub_gate` | replaces `RequestGate.check` with `ok` / `over_budget(n)` |

## Cases

### `test_public_caller_key.py`

| Case | Assertion |
|---|---|
| Two IPv6 addresses in one /64 | one key |
| Two /64s | two keys |
| `::ffff:203.0.113.5` | equals the key for `203.0.113.5` |
| Trusted header, two hops | key from the **last** hop, not the first (a forged first entry is sent beside the real last one) |
| Trusted header, unparseable hop | key from the socket peer |
| `TRUST_PROXY_HEADERS=0` | key from the peer regardless of the header |
| Any input | the address string never appears in the key, and the key is 64 hex chars |

### `test_public_validator.py`

| Case | Assertion |
|---|---|
| `""`, `"   "` | `400`, field `message` |
| message of `MAX+1` | `400`, field `message` |
| `@bob@mastodon` | `400`, field `message` — and **no record written** |
| email `"nope"` | `400`, field `email` |
| email of 400 chars | `400`, field `email` (not 422) |
| name of 400 chars | `400`, field `name` |
| rating `0`, `9`, `"x"` | accepted, rating dropped, record written |
| name `=SUM(A1)` | stored as `'=SUM(A1)` — the export neutralisation |
| valid body | `ParsedSubmission` with the message unchanged in `text` |

### `test_public_body_ceiling.py`

| Case | Assertion |
|---|---|
| `Content-Length` = ceiling+1 | `413`, body not read |
| no `Content-Length`, streamed past the ceiling | `413` mid-stream |
| body at the ceiling | passes through |
| after a `413` | `/health` still answers 200 (the worker survived) |
| a non-public path with a large body | untouched by the middleware |

### `test_public_route.py`

| Case | Assertion |
|---|---|
| unknown / closed / weak slug | three responses with **byte-identical** bodies, `404`, one `request` row each |
| gate returns `over_budget(1800)` | `429`, `Retry-After: 1800`, the wait in `message` |
| admission `stored` | `201` `{"status":"accepted"}` and nothing else in the body |
| admission `repeat` | `201` same body; `outcome=repeat_suppressed` logged; no new record |
| admission `rate_limited(900)` | `429`, `Retry-After: 900`, both places |
| missing salt / trust / service-role | `503`, and `/health` reports which |
| no bearer token, no workspace header | still `201` — the route ignores both |
| the message is `<script>alert(1)</script>` | stored verbatim; the response body contains no part of it |
| every outcome | exactly one `[public] outcome=…` line, with no address, hash prefix, message, name or email |

### `test_public_health.py`

| Case | Assertion |
|---|---|
| all config present | `200`, `status: healthy`, `public_form` both true |
| salt missing | **`503`**, `status: degraded`, `salt_configured: false` |
| `TRUST_PROXY_HEADERS=0` | `200` and `trust_proxy_configured: true` (legal locally) |
| `TRUST_PROXY_HEADERS=true` | `503`, degraded |
| any config | no key-type boolean in the body |

### `test_public_sql.py` (`requires_test_db`)

| Case | Assertion |
|---|---|
| ten concurrent submissions, ten distinct messages | exactly 5 records, 5 `admitted` rows, 10 `request` rows |
| the sixth | `rate_limited` with a wait ≤ 3600 |
| the same message twice inside the window | second returns `repeat`, one record |
| the same message to two workspaces | two records (the workspace is in the predicate) |
| an expired row | swept by the next request from anyone, including a probe |
| a probe from a closed door | one `request` row, no record |
| delete the workspace | the `admitted` rows survive with `workspace_id IS NULL` |
| `proacl` on the two functions | no grant to `PUBLIC`, `anon` or `authenticated` |
| `pg_class.relrowsecurity` | true, and `pg_policies` has no row for the table |

## Two tests that must exist before this Unit can be called done

1. **The open door** (`test_public_route` > `admission stored`) — because a route
   that refuses every visitor passes every refusal test, which is exactly how the
   deploy check was wrong before review-01 R-04.
2. **The ten-thread window** (`test_public_sql`) — because the whole rate limit is
   a claim about concurrency, and a stubbed admission cannot test it.

## What "done" means here

`check.ps1` green (lint, build, compile, 171 + ~34 tests, coverage ≥ 80% backend),
and the SQL suite reported honestly as either **passed** or **unproven**. Not
"skipped and counting as green".
