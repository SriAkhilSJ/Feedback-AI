# Code Summary — u2-public-form

**Built from:** `code-generation-plan.md` (approved), 12 steps.

## What was built

The product's only anonymous write: a workspace-scoped public submission that is
metered before it is validated, binds to the workspace in its URL, refuses the sixth
submission per network per hour, and never puts a name or an email into the text the
analysis sees.

| File | What it is |
|---|---|
| `backend/database/migrations/005_public_form.sql` | the ledger table, three indexes, RLS with no policy, and both functions with exact `REVOKE`/`GRANT` |
| `backend/app/services/public_form.py` | caller key (IPv6 /64, IPv4-mapped), door, validator, gate and admission calls, refusal shapes |
| `backend/app/middleware/body_ceiling.py` | a pure-ASGI 32 KB ceiling ahead of the routers, public prefix only |
| `backend/app/routes/public.py` | the route, six log outcomes, 201/400/404/413/429/503 |
| `backend/app/main.py` | router, the middleware, `expose_headers=["Retry-After"]`, the `/health` block and its 503 |
| `backend/app/core/errors.py` | `AppError.headers`, passed through by the handler (`D6`) |
| `backend/app/config.py` | the four public-form settings |
| `backend/tests/test_public_form.py` | 21 tests: key, validation, door, route, ceiling, health |
| `backend/tests/test_public_sql.py` | 7 `requires_test_db` tests for the functions themselves |
| `backend/.env`, `.env.example`, `render.yaml`, `check.ps1` | the two required settings, and the build step the gate was missing |

## What was applied to the live project

| Step | Result |
|---|---|
| `public_submission_events` | created, `relrowsecurity: true`, `pg_policies: 0` |
| `public_request_gate`, `public_submission_attempt` | `prosecdef: false` (INVOKER), `proacl: postgres \| service_role` |
| Smoke run | gate `ok` → admit `stored` → repeat `repeat`, one record; test rows deleted |
| `/health` | `200 healthy`, `public_form` both true |
| The route | `404` for an unknown slug, after one metered `request` row |

## Defects the build found that the reviews could not

| # | Defect | How it surfaced | Fix |
|---|---|---|---|
| 1 | `outcome` ambiguous in plpgsql: the OUT parameter shared the column's name | the first real admission raised `42702` | outputs renamed `decision` / `wait_seconds` |
| 2 | `CREATE OR REPLACE` cannot change a return type | re-applying the edited file raised `42P13` | the migration drops both functions first |
| 3 | The resolver crashed when the peer is not an IP | `TestClient` reports `"testclient"` | a non-IP peer buckets as `0.0.0.0` |
| 4 | `/health` required settings broke two existing tests | the 503-on-degraded rule did its job | a conftest fixture configures the form; the degraded test clears it |

## What is not proven

| Claim | State | Why |
|---|---|---|
| Ten concurrent submissions admit exactly five (NFR10.14) | **UNPROVEN** | `test_public_sql.py` is `requires_test_db` and skips without `SUPABASE_TEST_URL`. It is written, not run |
| The route's end-to-end behaviour against a real workspace | proven by hand, not by the suite | the suite stubs the two RPCs; the smoke run above exercised the real ones |
| The public page | not built | U5 owns it; this Unit serves the call |

## Deliberate behaviours worth knowing

- **The door ships closed.** `allow_public_submissions` defaults to `false` (migration
  004), and a 6-hex slug is refused regardless. Opening it is an owner action.
- **A refused request still writes one row.** Metering happens before validation, so
  the 404 path is not a free lookup oracle; it costs the caller a request unit.
- **`/health` answers 503 when degraded**, so `render.yaml`'s health check fails a
  release whose public route cannot serve, instead of passing it.
- **The message is stored verbatim** because the analysis needs it; the CSV
  neutralisation lands at export (`D5`), and name/email are neutralised at intake.

## Follow-ups this Unit leaves behind

| ID | Owner | What |
|---|---|---|
| `D2` | U1 | slug suffix raised to 64 bits for new workspaces |
| `D5` | U4, U5 | escape on render; neutralise a formula-leading value on CSV export |
| `D7` | U1 | `database.py` must refuse the publishable-key fallback for this route |
| — | this intent | `SUPABASE_TEST_URL` (Supabase CLI local stack) so the SQL suite runs |
