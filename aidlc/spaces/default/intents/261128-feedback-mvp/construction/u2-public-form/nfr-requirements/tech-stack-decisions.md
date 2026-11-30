# Technology Stack Decisions — u2-public-form

**Upstream:** `functional-design/functional-spec.md`, `functional-design/rules.md`, `codekb/AI-Feedback-Intelligence-System/technology-stack.md`, `aidlc/spaces/default/memory/team.md` (Code Style, Deployment)

The team's stack is fixed — FastAPI on Python 3.11, Supabase Postgres over
PostgREST, plain JSX on Vite. Every decision below either uses what is already
there or says why nothing new is needed.

| ID | Decision | Choice | Alternative rejected | Why |
|---|---|---|---|---|
| TS1 | Atomic admission | A Postgres function called over `rpc`, holding `pg_advisory_xact_lock` on `(workspace_id, caller_key)`, declared **SECURITY INVOKER** with `REVOKE EXECUTE … FROM PUBLIC, anon, authenticated` and a grant to `service_role` only | A read-then-insert from Python; a `SERIALIZABLE` transaction in Python (PostgREST has no transaction across calls) | PostgREST gives no multi-statement transaction, and the same pattern already exists as `create_workspace_with_owner`. The grant is part of the decision, not an afterthought: Postgres grants EXECUTE to PUBLIC by default, so an RPC with no REVOKE is callable with the publishable key (review-01 R-03). Migration 004 applies the same revoke to the existing function |
| TS2 | Rate-limit evidence | A table of events in Postgres, not a counter and not memory | An in-memory counter (lost on the free instance's sleep); an Redis instance (a new service on a free tier) | team.md: process-local state is not the store of record |
| TS3 | Caller key | `hashlib.sha256` over `salt + address`, and `hmac` + `secrets` for the cookie | A third-party rate-limiting library | Stdlib does both; a dependency would add a version to pin for twelve lines of code |
| TS4 | Address validation | `ipaddress` from the stdlib | A regex, or a package | `ipaddress` is exactly this check and is already available |
| TS5 | Email validation | `email-validator`, already a backend dependency | A regex | It is already installed for U1's pydantic models |
| TS6 | Schema change | Migration **`005_public_form.sql`**: one table, two indexes, one function, RLS enabled with no policy. (`004_public_door_and_grants.sql` already exists and is applied — it holds the door default and the grant revoke, and must not be reused for the table; two files numbered 004 in a hand-applied series is how a revoke goes missing — review-02 R-22) | A JSON column on the workspace, or reusing `feedback_records` for the events | Both would overload an entity that already means something else |
| TS7 | Cookie transport | `Set-Cookie` on 201 and 429, `HttpOnly; Secure; SameSite=Lax; Path=/api/public` | `localStorage` (not sent to the API) or a query parameter (leaks into logs) | A cookie is the only place the browser carries an identity the server issued |
| TS8 | Config surface | `PUBLIC_RATE_LIMIT_SALT`, `PUBLIC_RATE_LIMIT_PER_HOUR` (5), `PUBLIC_PROBE_LIMIT_PER_HOUR` (60), `TRUST_PROXY_HEADERS` (1 in production) | Hard-coded constants | Three of the four are deployment facts, and the team's rule is that secrets live in host environment variables |
| TS9 | Response shape | `{"status":"accepted"}` with FastAPI's default JSON response; the 429 built as an explicit `Response` so it can carry `Retry-After` | The shared `AppError` handler alone | The handler emits a body and no headers; a 429 without `Retry-After` breaks AC3.3.1 |
| TS10 | CORS | `Access-Control-Expose-Headers: Retry-After` on the public router | Relying on the message text only | The message carries the wait too, but the header is the contract C2 names |

## What this Unit adds to `requirements.txt`

Nothing. Every decision above uses the standard library or a dependency the
backend already declares, which is the point: the public route adds a table and a
function, not a service.

## Cost of the stack as chosen

| Line | Cost |
|---|---|
| One Postgres function per admission | Negligible; one transaction on indexed columns |
| One table with two indexes | A few rows per active hour per workspace |
| One HMAC per cookie | Microseconds |
| New external services | **None** |

## Sources

- The stack from `codekb/AI-Feedback-Intelligence-System/technology-stack.md`.
- Process-local state is not the store of record, and secrets live in host
  environment variables, from `aidlc/spaces/default/memory/team.md` >
  Deployment > Runtime limits and Configuration.
- `create_workspace_with_owner` as the precedent for a transactional RPC, from
  `backend/database/migrations/001_u1.sql`.
