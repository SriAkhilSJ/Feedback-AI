# Security Requirements — u3-team-and-data

**Upstream:** `functional-design/functional-spec.md` (WF7, WF8, WF9),
`functional-design/rules.md` (BR10.1–BR10.11), `functional-design/entities.md`
(Membership, RecordsExport, WorkspaceDeletion),
`inception/requirements-analysis/requirements.md` (NFR1, NFR2, NFR4, FR1.3, FR1.4,
FR7.1, FR7.2), `inception/contract-design/contract-summary.md` (C6, C7),
`codekb/AI-Feedback-Intelligence-System/technology-stack.md`.

Two routes carry the risk. The export is the product's **bulk read**: one authorised
call returns every record a business ever collected, so a role check that leaks,
resolved wrongly, is a data breach in one response. The delete is the product's only
**destructive** call, so a check that can be probed is a check that can be aimed. The
membership routes exist and are tested but cannot be reached with a second member in
v1 — the person's decision of 2026-11-29 — which is why every admin and member branch
below is exercised by a test rather than by a person.

| ID | Requirement | Target | Threat it answers | Verified by |
|---|---|---|---|---|
| NFR-S1 | Both routes resolve the session first and refuse an unauthenticated caller before any workspace is named | No bearer token → `401` with the shared envelope, on `GET /api/records/export` and `DELETE /api/workspaces/{id}`, and no database read happens before the refusal | An unauthenticated bulk read; a delete reachable by a stranger | Contract tests per route with no token, a malformed token and an expired token → `401`, asserted alongside a query-counting double that records **zero** table reads. This Unit adds its own two tests rather than leaning on NFR10.7 (u2-public-form's NFR-S1), which already walks the route table: a claim that depends on another Unit's suite is a claim that dies with a refactor there |
| NFR-S2 | The role matrix is one function, called at the route, before any target is read | `assert_role` (`backend/app/core/session.py:137-149`) is the only place a capability is decided; the export calls it with `("owner", "admin")` and the delete with `("owner",)`, and no route in this Unit compares `session.role` itself | A second, divergent copy of the matrix — the classic way an owner-only rule becomes owner-or-admin in one handler | A test that, for each route, calls it as `owner`, `admin` and `member` and asserts exactly `[204/200, 403, 403]` for delete and `[200, 200, 403]` for export; plus a source assertion that `session.role` appears in no route module of this Unit outside `assert_role`'s own file. Memberships for the admin and member cases are inserted directly by the test fixture, because v1 has no invite |
| NFR-S3 | A `403` is a function of the caller's own role and says nothing about anyone else | Body is exactly `{code, message, field}`. The message names the caller's own role and the roles required, e.g. `Your role (member) may not export the records. This action needs owner or admin.` — no workspace id, no membership id, no slug, no name, no email, no other person's role | A refusal that confirms which workspace, membership or person the caller named turns a `403` into a directory | For each route and each refused role: the body's key set is asserted equal to those three keys, and both `message` and the whole serialised body must match no id pattern (`(ws|mem|fb|run|ar|rec|rep|mt|tr)-[0-9a-f]{6,}`) and contain no `@` |
| NFR-S4 | Another workspace's row and no row at all are the same answer | `404`, byte-identical body, and the same number of database calls, for a real `mem-…` id belonging to a second workspace and for a random `mem-` + 12 hex (BR10.5) | An id that answers differently when it exists makes the endpoint a membership directory of other businesses, and the ids are guessable (`mem-` + 12 hex) | A two-workspace fixture: two requests, assert equal status, equal body and an equal call count recorded by the double. For `DELETE /api/workspaces/{id}` there is no distinguishable `404` to aim at: a workspace the caller cannot name is refused by the session before any lookup (NFR-S5), a member asking to delete their own gets the role refusal (NFR-S3), and the only `404` left is the owner asking for a workspace that is already gone (BR10.11) |
| NFR-S5 | The role check runs before the target lookup, and the session's own refusal is equally blind | A caller with no membership in a workspace answers `403` identically whether that workspace exists or not (`backend/app/core/session.py:110-117` produces one message for both), and a caller with no role in the target never reaches a lookup that could answer `404` | An ordering that answers `404` first and `403` second, or a session refusal that differs by existence, lets a stranger enumerate workspaces with two requests | Two calls with `X-Workspace-Id` set to a real foreign workspace id and to a random one: identical status and body. Plus an ordering test: the recording double shows **no query filtered by the requested workspace id** after the role check failed — session resolution reads its own memberships, and the assertion is about the target, not about those two reads |
| NFR-S6 | A value a spreadsheet would execute is neutralised at the moment the cell is written | Every string cell passes through one function that prefixes `'` when the value begins with `=`, `+`, `-`, `@`, a tab or a carriage return; `FORMULA_LEADERS` and `neutralise_for_export` move from `backend/app/services/public_form.py:37,148-150` to `app/core/csv_safety.py` so there is exactly one definition, and `services/public_form.py` re-exports them so U2's call sites and tests are unchanged (BR10.8, D5) | A customer types `=HYPERLINK("http://evil","click")` into a feedback message, and the owner opens the export in Excel: the file phones home, or runs `cmd` through a DDE payload | Four tests over one corpus of 20 leader-bearing strings (`=SUM(A1)`, `+1+1`, `-2+3`, `@SUM(A1)`, `\t=1`, `\r=1`, `=cmd\|' /C calc'!A0`, `=HYPERLINK(…)`, a value with a leading BOM, and so on) written into `text` and `customer_name`: (1) parse the output with `csv.reader` and assert **no cell in the whole file** begins with a leader; (2) strip the one apostrophe and assert the value equals what was stored — nothing else was altered; (3) a leader that is *not* the first character (`I rate it 5 = great`) is byte-identical, so the neutraliser is not corrupting prose; (4) a **manual** open of the produced file in Excel and in LibreOffice is recorded in the build report, because the automated tests prove the file cannot start a formula while only a human opening it proves the reader treats it as text |
| NFR-S7 | The file carries the eight columns the person chose, and nothing else | Header is exactly `id, text, submitted_at, rating, customer_name, source, category, sentiment`, in that order, always present. `submitter_email`, `submitter_address`, `source_file`, `source_row`, `dedupe_key` and `date_was_missing` are never written | A ninth column is a data-minimisation breach the person never agreed to: the whole point of a chosen column list is that the export cannot quietly grow an email column | The header row is asserted equal to the literal list; and, over a fixture whose record carries a `submitter_email`, every parsed cell of every row is asserted not to equal that email. The second assertion is the one that survives someone reordering the writer |
| NFR-S8 | The response headers cannot be injected and the file cannot be cached | `Content-Type: text/csv; charset=utf-8`; `Content-Disposition: attachment; filename="<slug>-records-<YYYY-MM-DD>.csv"`; `Cache-Control: no-store`; `X-Content-Type-Options: nosniff`. The filename is composed only from `session.workspace_slug`, which `_slug_for` restricts to `[a-z0-9-]` (`backend/app/routes/workspaces.py:33-38`) | A workspace named `x"\r\nSet-Cookie: a=b` becomes a response-splitting header; a shared proxy caches one business's full record set and serves it to the next caller | A workspace created with a name containing `"`, `\r`, `\n` and a `;`: assert the header block contains no CR or LF beyond the terminator, the filename matches `^[a-z0-9-]+-records-[0-9]{4}-[0-9]{2}-[0-9]{2}\.csv$`, and the three other headers are present by exact value |
| NFR-S9 | No personal data reaches a log line from this Unit | No record text, no `customer_name`, no email, no `submitter_address`, no bearer token, in any line this Unit writes, including its failure paths | A log is a permanent, widely-readable copy of exactly the data the export is authorised to hand out once | A fixture whose `text` **is** an email address and whose `customer_name` is a person's name; capture the `app.*` loggers at `DEBUG` across an export, a refusal and a delete, then assert neither value and not the request's token string appears |
| NFR-S10 | The delete's confirmation refusal reflects nothing the caller typed | `400` with `field: "confirmation"` and a fixed message; no part of the submitted value appears in the body or in a log line | The field is free text and may carry a customer's name pasted from elsewhere; a reflection here is both an XSS surface on the SPA and a leak | Send `confirmation: "<script>alert(1)</script>"` and, in a second case, a real customer name from another record; assert neither appears in the response body or the captured logs |
| NFR-S11 | The export is read-only | The export route issues no `INSERT`, `UPDATE`, `upsert` or `DELETE` through the database handle | A bulk endpoint that can be nudged into a write is a bulk endpoint that can be used to rewrite a workspace | A double whose `insert`, `upsert`, `update` and `delete` methods raise `AssertionError`; a full export runs against it and passes. This is the cheapest possible guard against a future "and let's stamp last_exported_at" |
| NFR-S12 | Every statement this Unit issues is filtered to the caller's workspace | Both routes read and write only through `core/scope.py` (`scope`, `scoped_*`, `backend/app/core/scope.py:57-59`) plus the two named exceptions: the memberships read that resolves the session, and the `workspaces` row a delete names by primary key after the session check (NFR2, BR7.6) | One missing filter in a bulk read is a cross-tenant breach that no other control catches, because there is no second fence (`core/scope.py` opens by saying so) | A recording double: run an export and a delete, then assert every `select`/`delete` it saw carried `workspace_id = <session workspace>`, with the two exemptions matched by name and asserted to be exactly two. A new unfiltered call fails the test that lists what the table saw |

## NFR4, clause by clause

NFR4 reads: *"No personal data appears in logs, URLs or error messages, and only masked
text leaves the system."* The two clauses bind this Unit differently, and the difference
is worth stating before someone reads the second one as a rule the export breaks.

| Clause | How it binds this Unit | Where it is required |
|---|---|---|
| No personal data in logs, URLs or error messages | Absolutely, on every path — including the export's success line, which is the one place a bulk read could dump a workspace into a log by accident | NFR-S9, NFR-S10, NFR-O3 |
| Only masked text leaves the system | It bounds the **analysis call**: what crosses to the model is masked (U1's masking, U2's NFRs). It is not a rule about a read surface, and it cannot be: `GET /api/feedback` already returns `text` unmasked to an authorised role (`backend/app/services/dashboard.py:210`), because a person reading their own customers' feedback is the product | Not claimed here. The export is that same read in bulk, behind the strongest role gate the product has (NFR-S2) and a column list the person chose (NFR-S7) |

Recording this is the point: an export that returned masked text would be useless
(`[email]` instead of the customer's sentence), and an export that claimed NFR4's second
clause would be claiming something the feedback screen does not do either.

## The chain

NFR-S1 stops the stranger, NFR-S2 stops a second copy of the matrix, NFR-S3 and NFR-S4
stop the refusal from becoming a directory, NFR-S5 stops the ordering from becoming an
enumeration, NFR-S12 stops a bulk read from crossing the tenancy fence at all, and
NFR-S6 to NFR-S8 stop the file itself from becoming the attack — the one place in the
product where a customer's text is handed to a spreadsheet, which executes what it
reads.

## What the export hands out, and to whom

| Column | Comes from | Authorised role | Neutralised |
|---|---|---|---|
| `id` | `feedback_records.id` (`fb-` + 16 hex) | owner, admin | yes, and never changes (starts with `f`) |
| `text` | `feedback_records.text`, stored raw for the analysis | owner, admin | **yes** — the leader case |
| `submitted_at` | `feedback_records.submitted_at`, ISO 8601 | owner, admin | yes, and never changes (starts with a digit) |
| `rating` | `feedback_records.rating`, an `INTEGER` the code constrains to 1–5 (`backend/app/services/intake.py:172-185`) | owner, admin | not applicable: rendered as a bare integer, and `-?\d+` from an `INTEGER` column cannot be a formula |
| `customer_name` | `feedback_records.customer_name`, from the person's own CSV | owner, admin | **yes** — it is the customer's chosen name, not yours |
| `source` | `csv` or `public` | owner, admin | yes, and never changes |
| `category` | the last completed run's `analysis_results.category`, validated against `analysis.CATEGORIES` (`backend/app/services/analysis.py:23-35,86-95`) | owner, admin | yes, because `category` is a `TEXT` column the database does not constrain and a legacy row may hold anything |
| `sentiment` | the same run's `analysis_results.sentiment` | owner, admin | yes, same reason |

The neutraliser runs over **every string cell**, not over the three that need it today.
The reason is the third column of the table: a schema that stores a model's answer in
an unconstrained `TEXT` column has no way to promise the answer's shape, and a rule
that enumerates its own exceptions is a rule that expires.

## What the export deliberately leaves behind

The public form stores a visitor's email on the record — `submitter_email` is written by
`public_submission_attempt` alongside `customer_name = p_name`
(`backend/database/migrations/005_public_form.sql:161-168`). The eight columns the person
chose do not include it, so an owner exporting their workspace receives every visitor's
name and message and **not** their email address. That is not an oversight in the column
list; it is the reason the list is worth being strict about (NFR-S7), and it is the one
place where a bulk read hands out less than the store holds.

## Accepted risks, stated rather than hidden

| Risk | Why it is accepted | Residual control |
|---|---|---|
| The person who exports takes the workspace's whole record set to their own machine | That is what FR7.1 asks for, and the alternative is no export | Role gate (`assert_role`), the eight-column limit (NFR-S7), one log line per export (NFR-O1), the `413` ceiling |
| The apostrophe is visible in the file (`'=SUM(A1)`) | Every mitigation that keeps a formula-safe value indistinguishable from a formula is a spreadsheet-version claim this product cannot test; a visible alteration is at least honest | The round-trip test proves the apostrophe is the only change, so a consumer can drop it |
| A member's `403` still tells *them* they are a member | They already know; `GET /workspaces` lists every membership with its role (`backend/app/routes/workspaces.py:41-57`) | Nothing else in the body, and nothing about anyone else (NFR-S3) |
| The membership routes cannot be reached in v1, so a person never exercises the admin/member branches | The person deferred invites on 2026-11-29; the alternative is shipping an invite nobody asked for | Every branch is a test (NFR-S2), and `traceability.json` records FR1.3 as `Deferred` with the partial reason spelled out rather than claimed as delivered |

## Amendments carried from upstream

Four statements in earlier artifacts do not match what this Unit's design says, and each
is recorded here rather than quietly contradicted in code.

| ID | Earlier statement | What this Unit does instead | Why |
|---|---|---|---|
| A1 | `functional-spec.md` > WF7 lists three outcomes for the export: `401`, `403`, `200` | Adds a fourth: `413 export_too_large` over `EXPORT_MAX_RECORDS` (NFR-SC1, TS10) | A ceiling with no refusal is not a ceiling. Recorded here and in `traceability.json` so the added failure path is a decision, not a surprise at review |
| A2 | U2's carried dependency `D5` assigns CSV neutralisation to **`u4-reports`** | This Unit owns it for the per-record export (NFR-S6); U4 keeps it for its own report CSV | D5 was written when the records export looked like U4's. `unit-of-work.md:12-13,54` gives the per-record export to U3 and says U4 "does not own the per-record export", so D5's owner list is stale for the half that matters here |
| A3 | `unit-of-work.md:42` says the deletion "cascades through the `WorkspaceDeleted` event" | No event: one statement and the database's cascade (NFR-RL1) | C6 settles it, and `functional-design/entities.md` already records the supersession. Restated because a reader of the Unit list would otherwise expect a handler |
| A4 | `unit-of-work.md:81` says U3's export "calls U4's export contract and permission check" | Nothing is called: the export is composed in this Unit and the permission is `assert_role` (U1's, via NFR-S2) | A cross-Unit call for a read this Unit can compose is a dependency with no payload. C7's in-process read contract already gives U3 its data |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR11.6 | NFR-S1 |
| NFR11.7 | NFR-S2 |
| NFR11.8 | NFR-S3 |
| NFR11.9 | NFR-S4 |
| NFR11.10 | NFR-S5 |
| NFR11.11 | NFR-S6 |
| NFR11.12 | NFR-S7 |
| NFR11.13 | NFR-S8 |
| NFR11.14 | NFR-S9 |
| NFR11.15 | NFR-S10 |
| NFR11.16 | NFR-S11 |
| NFR11.17 | NFR-S12 |

## Sources

- NFR1, NFR2, NFR4, FR1.3, FR1.4, FR7.1, FR7.2 from
  `inception/requirements-analysis/requirements.md`.
- BR10.1–BR10.11 from `functional-design/rules.md`; the eight columns and the
  neutralisation list from `functional-design/entities.md` > RecordsExport.
- `assert_role` at `backend/app/core/session.py:137-149`; the session's single refusal
  message at `:110-117`; the scope fence and its two documented gaps at
  `backend/app/core/scope.py:1-17`.
- `FORMULA_LEADERS` and `neutralise_for_export` at
  `backend/app/services/public_form.py:37,148-150`, which is the existing definition
  this Unit reuses rather than reinvents.
- `_slug_for`'s `[a-z0-9-]` alphabet at `backend/app/routes/workspaces.py:33-38`.
- `analysis.CATEGORIES` at `backend/app/services/analysis.py:23-35` and
  `normalise_category` at `:86-95`; `parse_rating` at
  `backend/app/services/intake.py:172-185`.
- The deferral of invites from `functional-design/entities.md` > What this Unit
  deliberately does not create, and `functional-design/rules.md` > The deferral this
  Unit carries.
