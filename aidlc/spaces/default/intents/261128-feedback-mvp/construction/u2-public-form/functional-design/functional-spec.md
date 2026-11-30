# Functional Specification — u2-public-form

One route, one form, one acknowledgement. This Unit is small on purpose: it is
the product's only anonymous door, and the specification is mostly about what it
refuses to be.

Revision 2 answers review-01: admission is one transaction, the door refuses a
message the analysis would refuse, the caller's limit is keyed by an address and
then a cookie, the probe path is metered, and the contract amendments this design
needs are stated as decisions rather than left implied.

## Scope

| In | Out |
|---|---|
| `POST /api/public/{workspaceSlug}/feedback` | The public page's markup — U5 renders it; this Unit serves the call |
| The rate limiter, its evidence and its probe metering | Reading anything back, in any form |
| The record the submission becomes | Rendering the authenticated feedback screen — U1's |
| Splitting name and email from the message | Analysing the record — the next run does that |

## WF6 — a visitor submits feedback

**Trigger.** A visitor opens a workspace's public link and sends the form.

**Preconditions.** The workspace exists, its slug carries 64 bits, and its
`settings.allow_public_submissions` is not false.

**Postconditions.** One `FeedbackRecord` exists in the workspace named by the URL
with `source = public`; one `PublicSubmissionEvent` records the slot; the visitor
holds an acknowledgement that says nothing about the workspace. A repeat of the
same message by the same caller inside the window is acknowledged without a
second record.

```mermaid
sequenceDiagram
    participant V as Visitor
    participant P as Public page (U5)
    participant A as API
    participant DB as Database

    V->>P: opens /f/{slug}
    P->>A: POST /api/public/{slug}/feedback
    A->>DB: resolve slug + door setting
    alt unknown, closed, or slug under 64 bits
        A->>DB: count this caller's probe events, insert one
        A-->>P: 404 (metered, no workspace slot spent)
    else known
        A->>A: validate message, email, masked-form safety
        alt invalid
            A-->>P: 400 naming the field
        else valid
            A->>DB: one transaction: advisory lock, count window, insert event + record, delete expired events
            alt window full
                A-->>P: 429 with the real wait, in the body and in Retry-After
            else admitted (or already stored by this caller)
                A-->>P: 201 {status: accepted}
            end
        end
    end
```

Text fallback: resolve the slug and its door setting; unknown, closed or a weak
slug answers 404 after counting the probe; otherwise validate the message, the
email and the masked form; then one database transaction takes an advisory lock
on the caller, counts the window, and either refuses with 429 and the real wait or
inserts the event and the record and answers 201.

**Steps.**

1. Read `workspaceSlug`. Resolve it to a workspace **and** its
   `settings.allow_public_submissions`. A bearer token or `X-Workspace-Id` header
   is ignored (BR9.6).
2. Resolve the caller key (BR9.7). Key on the address network: an IPv4-mapped IPv6
   peer is treated as its IPv4 address, an IPv6 caller as its /64, an IPv4 caller as
   the exact address. The address is the last hop of `X-Forwarded-For` **only when
   `TRUST_PROXY_HEADERS=1`**, else the socket peer, and it must parse as an IP.
   **No cookie is read and none is set** — see "How the cookie was removed" below.
   Never store the address.
3. Refuse before measuring when the door is closed or the slug carries fewer than
   64 bits (BR9.12): answer the same 404 an unknown slug gets, and count the probe
   against the caller's probe limit (BR9.10). A probe that exceeds its limit gets
   `429` with a wait, so the 404 path cannot be used as a free lookup oracle.
4. Validate: the trimmed message is 1..`MAX_FEEDBACK_TEXT_CHARS`; an email, when
   present, parses and is ≤320 characters; a rating outside 1–5 is **dropped, not
   refused** (BR1.3's posture — the page's own control stops it, and a stale
   client must not lose a message over it); and the masked form of the message
   passes the same identifier guard the analysis uses (BR9.11). Every refusal
   names the field and leaves the rest of the body untouched (AC3.1.2).
5. Admit in one transaction (BR9.4). A Postgres function takes
   `pg_advisory_xact_lock` on `(workspace_id, caller_key)`, deletes this
   workspace's events older than the window, counts what remains, and:
   - if the same caller already stored this normalised message in the window,
     returns `accepted` without a second record (BR9.8);
   - else if the count is at the limit, returns `rate_limited` with the seconds
     until the event whose expiry brings the count below the limit;
   - else inserts the event and the record and returns `accepted`.

   Because the count and both inserts are in that one transaction under that one
   lock, concurrent requests cannot admit a sixth, and a failure cannot leave a
   record without its event or a slot spent on nothing.
6. Answer. `accepted` → `201 {"status":"accepted"}`. `rate_limited` → `429` whose
   `detail.message` says when to try again **and** whose `Retry-After` header
   carries the same seconds; the public route's CORS configuration exposes that
   header, and the body carries the wait so the page can build AC3.3.1 even if a
   proxy drops it.

**Failure paths.**

| Condition | Answer | What the visitor sees |
|---|---|---|
| Unknown slug | `404` `not_found`, nothing written, no workspace slot, probe counted | "This link is not active." |
| Door closed, or slug under 64 bits | `404` `not_found`, same shape as unknown | "This link is not active." |
| Probe limit exceeded | `429` `rate_limited` + `Retry-After` | "Try again in N minutes." |
| Message missing or blank | `400` `invalid_input`, field `message` | Field error, text kept |
| Message over the ceiling | `400` `invalid_input`, field `message` | Field error naming the limit |
| Message that masking cannot make safe | `400` `invalid_input`, field `message` | "Please remove the contact details or symbols and try again." |
| Email present and unparseable, or over 320 characters | `400` `invalid_input`, field `email` | Field error, text kept |
| Sixth submission in the hour | `429` `rate_limited` + `Retry-After` + the wait in the message | "Try again in N minutes" |
| Database unavailable | `503` `database_unavailable` | "Something went wrong; try again." |

A rating outside 1–5 is not in this table because it is not a failure: it is
dropped and the submission is stored.

No path returns the record id, a count or a theme.

## Data

### `public_submission_events` (new)

| Column | Type | Constraint |
|---|---|---|
| `id` | TEXT | primary key, `ps-` + hash of the parts |
| `workspace_id` | TEXT | references `workspaces(id)` on delete cascade, **nullable** |
| `caller_hash` | TEXT | not null |
| `accepted_at` | TIMESTAMPTZ | not null |

`workspace_id` is null exactly for a probe: a 404 that could not name a
workspace. Those rows still need metering, and a nullable column is cheaper than
a second table with the same shape.

Index on `(workspace_id, caller_hash, accepted_at desc)` for the admission count,
and on `(caller_hash, accepted_at desc)` for the probe limit.

Expired rows are deleted inside the admission transaction for the workspace being
submitted to, and probe rows are deleted on the next probe from that caller. The
table therefore stays proportional to **the traffic of the last hour plus the
addresses that probed in it** — not to all traffic ever seen; a caller that
submits once and never returns leaves one row until it expires.

### `feedback_records` — unchanged

This Unit writes existing columns only. No migration extends the table.

### Privileges

The new table is created with row-level security **enabled and no policy**, which
denies every role except `service_role`. The route runs on the service-role key —
the one `backend/app/database.py` prefers — and a deployment that falls back to the
publishable key cannot write at all and says so at `/health` rather than silently
failing per submission. This matches `feedback_records`, which carries membership
policies that a non-member insert cannot satisfy.

### The one database function

`public_submission_attempt(workspace, caller_hash, message_key, message, name,
email, rating, record_id, dedupe_key, event_id, now, limit)` returns `accepted` or
`rate_limited(seconds)`. It exists for the same reason
`create_workspace_with_owner` does: PostgREST cannot wrap two inserts in one
transaction, and the limit is only a limit if the count and the insert cannot be
separated by a concurrent request.

## The cookie this route issues

`fb_src` is this route's own cookie, so nothing else has to exist for the
shared-address case to work:

| Property | Value |
|---|---|
| Contents | 16 random bytes, hex — no address, no workspace, nothing derived from the visitor |
| Signature | `value.HMAC-SHA256(value, PUBLIC_RATE_LIMIT_SALT)`; a mismatch means the cookie is ignored and the address key is used |
| Issued | `Set-Cookie` on every `201` and on every `429` |
| Attributes | `HttpOnly; Secure; SameSite=Lax; Path=/api/public; Max-Age=3600` |

Because the value is random and only the signature ties it to this deployment, it
cannot be forged into a fresh identity without the salt, and it says nothing about
the visitor if it leaks. A visitor who clears it simply returns to the address
key, which is the stricter of the two.

## The record as data

| Field | Public submission | A CSV import (U1) |
|---|---|---|
| `text` | the message | the text column |
| `customer_name` | optional name, ≤320 chars | the name column |
| `submitter_email` | optional email, ≤320 chars | never set |
| `source` | `public` | `csv` |
| `source_file`, `source_row` | `null` | the file and the row |

## Acceptance scenarios

| ID | Owner | Given | When | Then |
|---|---|---|---|---|
| AC3.1.1 | U5 renders, U2 serves | a workspace's public link | it is opened | the form appears without a sign-in; the route answers without a session |
| AC3.1.2 | U2 | an empty message | it is submitted | a field error names `message`, and the rest of the body is untouched |
| AC3.1.3 | U2 | a valid message | it is submitted | `201`, and the record exists in that workspace and in no other |
| AC3.1.4 | U2 | any accepted submission | the response returns | the body is `{"status":"accepted"}` and nothing else |
| AC3.2.1 | U5 renders, U2 guarantees | the form | it is read | it says name and email are optional and not sent for analysis |
| AC3.2.2 | U2 | a submission carrying a name and an email | the analysis runs | neither appears in the text sent to the model |
| AC3.3.1 | U2 | five accepted submissions from one caller in an hour | a sixth is sent | `429` with `Retry-After` and the wait in the message |
| AC1.5.3 | U2 | a submission | a run is started | the submission is in that run's analysis set |

## Contract amendments this design requires

These are decisions, not open questions. Each names the owner of the change.

| Contract | Change | Owner | Why |
|---|---|---|---|
| C5 — intake's in-process contract | **`Intake.submit` is not used.** U2 writes the record directly, and `RateLimited` leaves C5 for C2. | U1 and U2 together | Unit of Work gives the limiter to U2; C5 placed `RateLimited` behind U1's intake, which is what made the two documents disagree. The record shape is unchanged, so C5's `WorkspaceNotFound` and its payload stay U1's. |
| C2 — the public boundary | `503 database_unavailable` joins the documented responses; the 429 states that the wait appears in **both** the body and `Retry-After`, and that `Access-Control-Expose-Headers` carries the header. | U2 | Contract rule 4: the route's shape changes on both sides or it does not change. |
| C2 — `PublicSubmission.rating` | The `minimum`/`maximum` range is **removed from the schema**: an out-of-range rating is dropped, not refused, so a server honouring the schema must not answer 422. The form's own control is the only range enforcement. | U2 | Otherwise the contract and the design disagree about the same field. |
| C2 — rate-limit source | **The `fb_src` cookie is removed.** The limit is keyed on the address network alone (IPv6 /64, IPv4 exact), and no response sets a cookie. | U2 | A value the caller can clear is a bucket they can reset; review-02 R-19 showed the composed key admitted six and reset on demand. Cost, accepted: a shared network shares five. C2's response headers lose `Set-Cookie`. |
| C2 / C9 — public form timeout | The 15 s figure becomes **45 s** for this route, so a visitor survives the free instance's ~30 s wake. U5 must raise its client timeout to match. | U5, with U2 recording the figure | The change reaches another Unit, so it is recorded rather than assumed. |
| C2 / U1 — slug | The anonymous door requires a 64-bit suffix; U1 must raise it from 6 to 16 hex characters. **Every workspace that exists today carries 24 bits, so its public page answers 404 until the owner regenerates the link and opts in.** | U1 creates, U2 enforces | A 24-bit identifier on the only anonymous write is guessable. One answer, applied to existing rows as well as new ones: the door is closed for them, not quietly reopened. |

## NFR posture

| Concern | How this Unit meets it |
|---|---|
| Abuse (NFR2) | One transaction per admission under an advisory lock; five per caller per hour, exact; probes metered separately; the door is closed until an owner opens it |
| Cost | Each accepted record is one paid model call in the next run. The bound is five per caller per hour, the repeat suppression (BR9.8), the 512 MB/one-worker host, and the owner's ability to close the door. This is stated, not hidden: an open public form on a paid provider has a cost ceiling the owner controls, and no server-side cap on public records exists in v1. |
| Privacy (BR8.3) | The address is hashed with a server-side salt before it is stored or logged; the cookie carries 16 random bytes and says nothing about the visitor; no name or email enters `text` |
| Performance (NFR3) | One function call doing one count and two inserts on indexed columns; inside the 5-second p95 |
| Cold start | The free instance takes ~30 s to wake. The page waits 45 s (C2/C9 amendment) before reporting failure, and a retry is safe because BR9.8 suppresses the repeat. |
| Restart safety | The window is in the database, so a sleeping instance does not reset a caller's limit |
| Configuration | `PUBLIC_RATE_LIMIT_SALT` and `TRUST_PROXY_HEADERS=1` are both required in production; the route refuses to serve without either, the same posture U1 takes with the provider key. `/health` reports both, so a misconfiguration is visible before a visitor finds it. |

## Resolved since review-01

| Finding | Resolution |
|---|---|
| Count-then-insert is not atomic | BR9.4 and the one function; the wait is derived from the event whose expiry frees a slot |
| One message can fail every future run | BR9.11 refuses it at the door; dependency `D1` makes the run worker's per-record refusal non-fatal for CSV too |
| Retried submission duplicates | BR9.8 states what the door does (suppression inside the window) and what it cannot do (a client-supplied idempotency key does not exist on a plain form) |
| Rating specified twice | Dropped, never refused, and said once |
| `Retry-After` unreadable across CORS | The wait is in the message as well as the header, and the header is exposed |
| 404 path unmetered | BR9.10, with probe rows in the same table |
| Slug entropy | BR9.12 and the C2/U1 amendment |
| Table grows forever | Expiry is inside the admission transaction; the claim is corrected |
| RLS unstated | The table denies every role but `service_role` |
| `allow_public_submissions` ignored | BR9.1 and BR9.12 honour it, and a closed door is a 404 |
| Name and email unbounded | Both capped at 320 characters |

## Open question carried into NFR Requirements

**The salt.** `PUBLIC_RATE_LIMIT_SALT` must be set per deployment, and rotating it
resets every window. This Unit refuses to start the route without one rather than
falling back to an unsalted hash — the same posture U1 takes with the provider key.
