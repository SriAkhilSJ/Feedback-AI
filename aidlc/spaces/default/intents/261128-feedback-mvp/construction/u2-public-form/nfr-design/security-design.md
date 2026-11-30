# Security Design — u2-public-form

**Upstream:** `nfr-requirements/security-requirements.md` (NFR-S1–S15), `functional-design/rules.md` (BR9.1–BR9.12), `functional-design/functional-spec.md` (WF6, Contract amendments), `inception/contract-design/contract-summary.md` (C2)

This is the product's only anonymous door. The design below is the mechanism behind
each security requirement; where a requirement could only be met by giving up a
contract term, the trade is stated.

## Trust boundary

```mermaid
flowchart LR
    I[Internet] -->|body ≤ 32 KB| R[PublicRoute]
    R -->|slug only| D[(workspaces)]
    R -->|network key| Q[[public_submission_attempt]]
    Q -->|record + event| T[(feedback_records<br/>public_submission_events)]
    subgraph app[API process]
      R
    end
```

Everything left of `PublicRoute` is hostile. Nothing right of it is reachable
without passing the gate.

| Asset | Exposure | Control |
|---|---|---|
| Workspace existence | A 404 for unknown, closed, or weak slug — identical | NFR-S1, NFR-S6 |
| The visitor's address | Never stored, never logged | NFR-S2, NFR-S15 |
| The rate-limit evidence | RLS on, no policy, `service_role` only | NFR-S9 |
| The admission function | `SECURITY INVOKER`, `REVOKE` from `PUBLIC, anon, authenticated` | NFR-S9, migration 004's pattern |
| The message | Stored verbatim, escaped at render, neutralised at export | NFR-S4, D5 |

## The caller key (NFR-S3, NFR-S15)

```
network(ip):
    if ip.ipv4_mapped:  → str(ip.ipv4_mapped)          # ::ffff:1.2.3.4 is 1.2.3.4,
                                                       # not a /64 (review-02 R-14)
    IPv6 → str(ipaddress.IPv6Network(f"{ip}/64", strict=False).network_address)
    IPv4 → str(ip)
caller_hash = sha256(PUBLIC_RATE_LIMIT_SALT + network(ip)).hexdigest()
```

No cookie, no header, no query parameter. The `fb_src` cookie C2 named is
**dropped**: a value the caller presents can be cleared to reset an exhausted
bucket, and a limit a caller can reset bounds nothing. The cost is stated in the
accepted risks — a shared network shares five per hour.

## Address resolution (NFR-S7)

| Situation | Keyed on |
|---|---|
| `TRUST_PROXY_HEADERS=1` and the **last** `X-Forwarded-For` entry parses as an IP | that IP |
| `TRUST_PROXY_HEADERS=1` and it does not parse | the socket peer |
| `TRUST_PROXY_HEADERS=0` | the socket peer |
| `TRUST_PROXY_HEADERS` absent | **503** — not a silent default |

The last entry is the one the platform's own proxy appended. The first is whatever
the caller typed.

## Metering: one row per request, two counts (NFR-S7, NFR-S10, NFR-S12, review-01 R-02)

The admitted path alone cannot meter a 404, so there are **two calls**, and the
table carries one row per request:

| Call | When | Locks | Writes | Counts |
|---|---|---|---|---|
| `public_request_gate(caller_hash, workspace_id?, now, probe_limit)` | every request, before validation | `pg_advisory_xact_lock` on the caller only | the global sweep, then one row with `outcome='request'` and the workspace id when the slug resolved, else null | the caller's rows in the last hour against the **probe** limit |
| `public_submission_attempt(...)` | only after validation passes | the same key **plus** the workspace | one row with `outcome='admitted'` and the message key, plus the record | the caller's `admitted` rows in the window against the **rate** limit |

Consequences, stated so they are not discovered later:

- **NFR-S8's expectation is corrected**: ten concurrent valid submissions from one
  caller yield **5 records and 5 `admitted` rows**, plus 10 `request` rows. The
  requirement said "5 events", which was written before the gate existed.
- A 404, a closed door and a `400` each write exactly **one `request` row** and no
  record — which is what NFR-S12 asked for, and it means the validation path is
  metered rather than free (review-01 R-02's second half).
- The probe burst signal is the count of `request` rows whose `workspace_id` is
  null, so it stays distinguishable from ordinary traffic.
- The **sweep runs in the gate**, which every request reaches; the admission path
  therefore inherits a swept table rather than sweeping again.

**Contention.** The gate's lock is per caller, so two callers never wait on each
other. The sweep runs on **every request** and deletes only rows already outside
every window, so a caller cannot be blocked by another caller's admission. An
earlier revision claimed a ten-second bound on the sweep; the code does not
implement one, and at one worker with a table holding at most an hour of requests,
the honest statement is that the sweep is a cheap indexed delete per request rather
than a rate-limited one. If a second worker is ever added, that becomes the thing to
revisit first.

## The admission function (NFR-RL1, NFR-S8, NFR-SC1, NFR-S14)

```sql
CREATE OR REPLACE FUNCTION public.public_submission_attempt(
    p_workspace_id TEXT, p_caller_hash TEXT, p_message_key TEXT,
    p_message TEXT, p_name TEXT, p_email TEXT, p_rating INTEGER,
    p_record_id TEXT, p_dedupe_key TEXT, p_event_id TEXT,
    p_now TIMESTAMPTZ, p_limit INTEGER
) RETURNS TABLE (outcome TEXT, retry_after_seconds INTEGER)
LANGUAGE plpgsql SECURITY INVOKER AS $$
DECLARE v_count INTEGER; v_free_at TIMESTAMPTZ; v_repeat BOOLEAN;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtext(p_workspace_id), hashtext(p_caller_hash));

    -- the sweep runs here, on every call including a refused one, with no
    -- workspace predicate: a dormant workspace must not keep its rows forever
    DELETE FROM public.public_submission_events
     WHERE accepted_at < p_now - interval '1 hour';

    SELECT count(*) INTO v_count
      FROM public.public_submission_events
     WHERE workspace_id = p_workspace_id AND caller_hash = p_caller_hash
       AND outcome = 'admitted'                   -- review-02 R-13: the gate's own
       AND accepted_at >= p_now - interval '1 hour';  -- request rows are NOT admissions

    -- repeat first: a visitor whose response was lost must not be told to wait an
    -- hour for a record that already exists (review-01 R-04)
    SELECT EXISTS (
        SELECT 1 FROM public.public_submission_events
         WHERE workspace_id = p_workspace_id      -- review-01 R-05: the workspace
           AND caller_hash = p_caller_hash        -- was missing from this predicate
           AND message_key = p_message_key
           AND accepted_at >= p_now - interval '1 hour'
    ) INTO v_repeat;
    IF v_repeat THEN RETURN QUERY SELECT 'repeat', 0; RETURN; END IF;

    IF v_count >= p_limit THEN
        -- the event whose expiry drops the count BELOW the limit (review-01 R-06);
        -- min() is right only at exactly the limit
        SELECT accepted_at INTO v_free_at
          FROM public.public_submission_events
         WHERE workspace_id = p_workspace_id AND caller_hash = p_caller_hash
           AND accepted_at >= p_now - interval '1 hour'
         ORDER BY accepted_at ASC
         OFFSET (v_count - p_limit) LIMIT 1;
        RETURN QUERY SELECT 'rate_limited',
            ceil(extract(epoch FROM (v_free_at + interval '1 hour' - p_now)))::int;
        RETURN;
    END IF;

    INSERT INTO public.feedback_records (...) VALUES (..., p_message, ...);
    INSERT INTO public.public_submission_events (id, workspace_id, caller_hash, message_key, accepted_at)
         VALUES (p_event_id, p_workspace_id, p_caller_hash, p_message_key, p_now);
    RETURN QUERY SELECT 'stored', 0;
END $$;

REVOKE EXECUTE ON FUNCTION public.public_submission_attempt(...) FROM PUBLIC, anon, authenticated;
GRANT  EXECUTE ON FUNCTION public.public_submission_attempt(...) TO service_role;
```

Three properties this buys: the count and both inserts cannot be separated by a
concurrent request; a repeat inside the window writes nothing but still answers
`accepted`; and the sweep runs even when the request is refused, which is the case
the closed door produces on every probe.

The function is `SECURITY INVOKER` **on purpose**. Under `SECURITY DEFINER` the
caller's arguments would be the authority — including `p_caller_hash` and
`p_limit` — and every control in this document would become advisory.

## Body ceiling (NFR-S13, review-01 R-08)

The ceiling cannot live in a route or a `Depends`: FastAPI reads the body before
either runs, so a gate there would refuse a body it had already buffered.

| Piece | Where | Behaviour |
|---|---|---|
| `BodyCeilingMiddleware` | a pure ASGI middleware, registered in `create_app` **outside** the routers, active only for the `/api/public/` prefix | wraps `receive`; counts bytes as they arrive and stops at the ceiling + 1 |
| `Content-Length` present and over | the same middleware, before reading | answers `413` and never calls the downstream app |
| No `Content-Length` | the same middleware | answers `413` the moment the running count exceeds the ceiling |
| Body over the text ceiling or an over-long `name`/`email` | `SubmissionValidator` | `400` with `detail.field` — **not** 422: the pydantic model carries no length constraint that would pre-empt it (review-01 R-10) |

The middleware answers in the same envelope `error_payload` produces
(`detail.code`, `detail.message`, `detail.field`), because it runs before the app's
own handlers. `PUBLIC_MAX_BODY_KB` is a module constant here only because the
limits that protect the worker are not deployment policy; the rate and probe limits
stay settings because an operator genuinely tunes them.

## The message is data (NFR-S4, BR9.11)

| Stage | What happens |
|---|---|
| Intake | `contains_identifier(mask(message))` false, else `400` field `message` |
| Storage | The literal text, because the analysis needs it |
| Render | U5 escapes — the message never reaches an HTML string in this Unit |
| Export | U4 prefixes a leading `= + - @`, tab or CR with `'` (D5) |
| Name and email | Neutralised **at intake**, because those fields exist only to be shown and exported |

## Secrets and configuration (NFR-S10, review-01 R-11, R-12)

| Setting | Rule | Absence or bad value |
|---|---|---|
| `SUPABASE_SERVICE_ROLE_KEY` | **required by this route** | `503` and `/health` `degraded`. No fallback to the publishable key: RLS-with-no-policy would refuse every insert and the visitor would meet an unexplained `503` per submission instead of a configuration refusal |
| `PUBLIC_RATE_LIMIT_SALT` | ≥ 32 bytes of entropy | `503`, `/health` `degraded` |
| `TRUST_PROXY_HEADERS` | exactly `"1"` or `"0"` | any other value (`true`, `TRUE`, empty) is **absent** → `503` |
| `PUBLIC_RATE_LIMIT_PER_HOUR` | 5, tunable | defaults to 5 |
| `PUBLIC_PROBE_LIMIT_PER_HOUR` | 60, tunable | defaults to 60 |
| `PUBLIC_MAX_BODY_KB` | 32, a module constant | not configurable, see Body ceiling |

A salt shorter than 32 bytes is refused rather than warned about, because a
one-character salt satisfies every presence check while making each stored hash
invertible over a 2^32 IPv4 space.

## Refusal shapes (NFR-S1, NFR-S11, review-01 R-09)

| Case | Status | Body | Header |
|---|---|---|---|
| Unknown / closed / weak slug | 404 | `detail.code`, `detail.message` | — |
| Over the request budget | 429 | `detail.*` + the wait in `message` | `Retry-After` |
| Field refusal | 400 | `detail.code`, `detail.message`, `detail.field` | — |
| Over the body ceiling | 413 | `detail.code`, `detail.message`, `detail.field=body` | — |
| Rate limited | 429 | `detail.*` + the wait in `message` | `Retry-After` |
| Accepted | 201 | `{"status":"accepted"}` only | — |

Two changes to U1's files are required for the `Retry-After` column to be true, and
they are recorded as dependency `D6` rather than assumed:

1. `AppError` gains an optional `headers` map, passed through by
   `_app_error_handler` — today it returns `JSONResponse(status_code, content)`
   with no headers, so a 429 raised the normal way drops the header.
2. `CORSMiddleware` in `main.py` gains `expose_headers=["Retry-After"]`. It is
   app-wide, not per-router, so the design says so instead of claiming otherwise.
   The same wait is repeated in `message`, so a proxy that strips the header does
   not break AC3.3.1.

## Requirement IDs

This design implements NFR10.7–NFR10.21 (security), NFR10.27–NFR10.34 (reliability)
and NFR10.38 (health). The register lives in
`../nfr-requirements/security-requirements.md`.

## Sources

- NFR-S1–S15 from `nfr-requirements/security-requirements.md`.
- The revoke pattern from `migrations/004_public_door_and_grants.sql`, applied to
  the live project (`proacl` now names `service_role` only).
- C2's route and error shapes from `inception/contract-design/contract-summary.md`.
