# Security Requirements — u2-public-form

**Upstream:** `functional-design/functional-spec.md` (WF6, Data, Contract amendments), `functional-design/rules.md` (BR9.1–BR9.12), `inception/requirements-analysis/requirements.md` (NFR1, NFR2, NFR4, FR3.5), `inception/contract-design/contract-summary.md` (C2), `codekb/AI-Feedback-Intelligence-System/technology-stack.md`

This is the one route a stranger can call. Every requirement below exists because
the route has no session to lean on: it must assume the caller is hostile, the
body is arbitrary, and the address header is a claim.

Revision 2 answers review-01. Six requirements are new or reshaped: the cookie's
stability (NFR-S3), the body ceiling (NFR-S13), the function's grants (NFR-S9), the
exact forwarding entry (NFR-S7), the workspace filter (NFR-S14), and the caller key's
prefix aggregation (NFR-S15).

| ID | Requirement | Target | Threat it answers | Verified by |
|---|---|---|---|---|
| NFR-S1 | The route is the only unauthenticated write, and it reads nothing back | Every route outside `/api/public/*` and `/health` refuses a caller with no session, 401 (NFR1, AC4.2.2); the public route returns no workspace id, record id, count or theme in any response | A public route that leaks a fact becomes an oracle for the rest of the product | A contract test that walks the route table and asserts 401 for every authenticated route, plus a test asserting the exact body of a 201 |
| NFR-S2 | The address is never stored or logged | Only `sha256(salt + caller key)` reaches the database; **no log line carries even a prefix of it** (review-01 R-09) | A 2^32 IPv4 space makes an 8-hex prefix invertible in seconds, and a stable prefix links a person across lines | A test that greps the stored row **and the log output** for the literal address and for any 8-hex run derived from it |
| NFR-S3 | The caller key is the address network, and **nothing the caller presents can create a new bucket** (review-02 R-19) | `caller_hash = sha256(salt + network)` where `network` is the IPv6 /64 or the IPv4 address. The `fb_src` cookie is **not** part of the key: a value the caller supplies, clears or forges can always mint a fresh bucket, and a limit a caller resets on demand bounds nothing. C2's cookie fallback is amended away in `functional-spec.md` > Contract amendments | The composed-key mistake: six submissions admitted because the first carried no cookie and the rest carried one, and an exhausted bucket reset by deleting the cookie | Two consecutive accepted submissions resolve to the same caller hash; deleting the cookie changes nothing; the sixth is refused |
| NFR-S4 | Message content is treated as data, never markup | Stored in `text`; nothing server-side renders HTML, Markdown or a template from it; every renderer escapes (U5) | Stored XSS through an anonymous form | A test that stores `<script>` and asserts every endpoint returning it answers JSON containing the literal string; the escaping assertion lives in U5's suite (D5) |
| NFR-S5 | A message the analysis would refuse is refused at the door | `contains_identifier(mask(message))` is false, else 400 | One record the pipeline cannot send would fail every later run (D1 is the systemic half) | A test posting `@bob@mastodon` asserting 400, field `message`, and no record written |
| NFR-S6 | The anonymous door is closed unless an owner opens it, and its slug carries 64 bits | A slug suffix under 16 hex characters answers 404; the door serves only when `settings.allow_public_submissions` is **explicitly `true`** — an absent key is closed | Guessing a workspace name must not grant write access, and a schema default must not open the door | Three tests: absent key → 404, false → 404, true + 64-bit slug → served. The live default is now `false` (migration 004) |
| NFR-S7 | Admission cannot be bypassed by rotating a header | The forwarding address is the **last** entry of `X-Forwarded-For`, honoured only when `TRUST_PROXY_HEADERS=1`, and only if it parses as an IP; otherwise the socket peer. `TRUST_PROXY_HEADERS=0` is a legal "do not trust headers"; **absence** of the variable is a 503 | A caller-supplied first entry would be a per-request fresh bucket (review-01 R-04) | A test that sends a forged first entry beside the real last one and asserts the caller key came from the last; trusted/valid, trusted/malformed, and `0` cases |
| NFR-S8 | The rate limit is atomic | One transaction; 10 parallel submissions with **10 distinct messages** yield exactly 5 records and 5 events | A count-then-insert race admits a sixth | A concurrency test against a scratch database (see NFR-P6) |
| NFR-S9 | The table **and the function** are closed by default | RLS enabled with no policy; `public_submission_attempt` is **SECURITY INVOKER** with `REVOKE EXECUTE … FROM PUBLIC, anon, authenticated` and a grant to `service_role` only | Postgres grants EXECUTE to PUBLIC by default, so the RPC is callable at `/rest/v1/rpc/…` with the publishable key that ships in the browser bundle; a DEFINER function would let the caller supply their own caller hash and limit (review-01 R-03) | A test against the live schema asserting RLS is on, the policy set is empty, and `proacl` names only `service_role`. Migration 004 already applies the same revoke to `create_workspace_with_owner` |
| NFR-S10 | Required configuration refuses rather than degrades | `PUBLIC_RATE_LIMIT_SALT` absent or **shorter than 32 bytes** → 503; `TRUST_PROXY_HEADERS` absent → 503. No unsalted fallback, no implicit trust | A one-character salt satisfies a presence check and makes every stored hash invertible over a 2^32 space (review-01 R-09) | A test that unsets each and asserts 503, plus a test that a 4-byte salt is refused |
| NFR-S11 | Errors never echo input | No error body or log line contains the message, the email, the name or the address; the field name is safe to echo | A refusal must not become a reflection channel | A test that posts an address inside the message and asserts it appears in no response or log |
| NFR-S12 | The door can be closed | `settings.allow_public_submissions = false` answers 404, writes exactly one probe row and nothing else (review-01 R-06) | The owner's only lever against abuse | A test toggling the flag and asserting the record count is unchanged and exactly one probe row exists |
| NFR-S13 | The request body is bounded before it is parsed (new) | A body over `PUBLIC_MAX_BODY_KB` (32 KB) is refused with 413 and is never buffered whole; `name` and `email` over 320 characters are **refused**, not truncated | One anonymous POST of a few hundred MB fills the 512 MB worker and takes the API down (review-01 R-02) | A test posting a 64 MB body asserting 413 and that `/health` still answers afterwards; a test posting a 400-character name asserting 400 |
| NFR-S14 | Every admission statement is workspace-scoped — **except the two named exemptions** (new) | The count, the repeat check and both inserts filter on the workspace resolved from the slug. **Exempt, by design:** the global expiry sweep (NFR-SC1, no predicate on purpose) and the probe insert (a null workspace, because the probe names none) (review-02 R-20) | NFR2: no query crosses workspaces | A two-workspace test: a submission to A leaves B's records, events and window untouched |
| NFR-S15 | The caller key aggregates to a network, not an interface (new) | An IPv6 caller is keyed on its **/64**; an IPv4 caller on the exact address | An ordinary client holds 2^64 addresses in its own /64 and can rotate the interface identifier at will, so a per-address key is not a per-person key (review-01 R-08) | A unit test over `ipaddress`: two addresses in one /64 give one key; two /64s give two |

## The chain

NFR-S7 stops a caller rotating their identity, NFR-S15 stops a network rotating it
for them, NFR-S3 stops a fresh cookie doing the same, NFR-S8 stops a burst
outrunning the counter, NFR-S9 stops the key they never see from reading the
evidence or calling the function themselves, and NFR-S10 stops a missing setting
from silently removing any of the five.

## Every request is metered, not only the probe (review-01 R-07)

The door spends one budget unit **before validation**, under the same
`PUBLIC_PROBE_LIMIT_PER_HOUR` (60) per caller: a request that later fails
validation, or answers 404, has already cost its unit. Without this, an empty body
sent to a valid open workspace answers 400 while an unknown slug answers 404 — an
exist-and-is-open oracle at no metered cost — and one caller can force unbounded
`mask()`, identifier-guard and `email-validator` work on a single worker without
ever spending a slot.

## Content that will leave the system (review-01 R-10)

| Field | Stored as | Neutralised at intake | Rendered/exported by |
|---|---|---|---|
| `message` | the raw text, because the analysis needs it | no — analysis requires the literal text | U5 escapes on render; **U4 must neutralise a leading `=`, `+`, `-`, `@`, tab or CR when exporting CSV** (D5) |
| `name` | ≤320 chars | **yes** — a leading formula character is prefixed with `'` at intake, because this field exists only to be shown and exported | U5, U4 |
| `email` | ≤320 chars, validated | not applicable (a valid address cannot start with a formula character) | U5, U4 |

Storing the raw message and neutralising at the export is the only split that keeps
the analysed text identical to what the visitor wrote.

## Accepted risks, stated rather than hidden

| Risk | Why it is accepted | Residual control |
|---|---|---|
| A shared address reaches five per network, not five per person | A caller-chosen key can always mint fresh buckets, so the cookie cannot carry the limit (review-02 R-19); C2's fallback is amended away | Five per hour per /64, probe metering, the door closed by default |
| A caller with many networks (many /64s) can spend many slots | Rate limiting by network is what FR3.4 specifies; IP reputation is out of scope for v1 | Five per hour per network, the probe budget, the door's default-off state |
| The message is stored before it is proven safe to export | FR3.1 promises an acknowledgement, not a moderation queue | Per-record refusal at the door (NFR-S5), D1 at the run worker, D5 at the export |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR10.7 | NFR-S1 |
| NFR10.8 | NFR-S2 |
| NFR10.9 | NFR-S3 |
| NFR10.10 | NFR-S4 |
| NFR10.11 | NFR-S5 |
| NFR10.12 | NFR-S6 |
| NFR10.13 | NFR-S7 |
| NFR10.14 | NFR-S8 |
| NFR10.15 | NFR-S9 |
| NFR10.16 | NFR-S10 |
| NFR10.17 | NFR-S11 |
| NFR10.18 | NFR-S12 |
| NFR10.19 | NFR-S13 |
| NFR10.20 | NFR-S14 |
| NFR10.21 | NFR-S15 |

## Sources

- NFR1/NFR2/NFR4 from `inception/requirements-analysis/requirements.md`.
- C2's 429/`Retry-After` and the `fb_src` fallback from
  `inception/contract-design/contract-summary.md`.
- The grant posture from `pg_proc.proacl` on the live project, checked after
  migration 004.
- The deployed schema's door default from `migrations/004_public_door_and_grants.sql`
  (which supersedes the `true` default in `001_u1.sql:32`).
