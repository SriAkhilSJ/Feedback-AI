# Entities — u2-public-form

**Upstream:** `inception/units-generation/unit-of-work.md` (the U2 definition), `inception/domain-design/components.md` (FeedbackIntake owns the submission path; IdentityAccess owns the workspace it binds to), `inception/requirements-analysis/requirements.md` (FR3.1–FR3.5), `inception/user-stories/stories.md` (US3.1–US3.3), `inception/contract-design/contract-summary.md` (C2, C9)

The public submission is one unauthenticated write into an entity U1 already
owns. It adds no table to the product's model except the one that makes the rate
limit survive a restart, and it deliberately does not add a second way to store
feedback.

## PublicSubmission — the command

What arrives in the request body. It is never persisted as such: the fields are
split between the record's text and its identity columns, which is the mechanism
that keeps a name out of the analysis.

| Attribute | Type | Required | Rule |
|---|---|---|---|
| `message` | string | yes | After trimming, at least 1 character and at most `MAX_FEEDBACK_TEXT_CHARS`; its masked form must pass the analysis identifier guard (BR9.11) |
| `name` | string | no | Stored as `FeedbackRecord.customer_name`, at most 320 characters; never part of the analysed text |
| `email` | string | no | Stored as `FeedbackRecord.submitter_email`, at most 320 characters; must parse as an address when present |
| `rating` | integer | no | 1–5; a value outside the range is **dropped, not refused** — a stale client must not lose a message over a radio button (BR1.3's posture) |

`workspaceSlug` is not a body field: it is the page's URL, and it is the only
thing that decides which workspace receives the submission.

## FeedbackRecord — reused, not extended

U1's entity, written by this Unit with three fields it does not otherwise set:

| Attribute | Value here | Why |
|---|---|---|
| `source` | `public` | The export and the record view can say where a record came from |
| `source_file` / `source_row` | `null` | There is no file and no row |
| `submitter_email` | the optional email, or `null` | Kept out of `text`; masked if it ever appears inside it |

Everything else is what U1 already defines: `id`, `text`, `submitted_at`,
`rating`, `customer_name`, `dedupe_key`, `date_was_missing`,
`workspace_id`.

**Invariant.** `text` is exactly the submitted message. No code path
concatenates a name, an email or an address into it. That is what makes
AC3.2.2 structural rather than a promise: the analysis payload is built from
`text` alone (BR3.7 in U1), so a field that never enters `text` cannot be sent.

**The invariant has a second half, added after review-01.** A message whose
*own* content still trips the analysis guard (a masked form that leaves a
handle-shaped token) must never become a record at all: BR9.11 refuses it at the
door. Structural privacy protects the name and email; BR9.11 protects the next
run from the message itself. It is a door-level guard, so the run worker needs its
own per-record refusal rule too — dependency `D1`.

## PublicSubmissionEvent — the rate-limit evidence

One row per accepted submission, and one per refused probe, kept for one hour. A
counter row would be smaller and wrong: it cannot answer "when does the third slot
free up" without approximating, and a fixed window lets ten through in two
minutes across a boundary.

| Attribute | Type | Notes |
|---|---|---|
| `id` | TEXT | `ps-` + a content hash of the parts below |
| `workspace_id` | TEXT, nullable | Which workspace's limit was consumed; **null for a probe** (a 404 that named no workspace) |
| `caller_hash` | TEXT | `sha256(salt + address)`, or the hash of the verified `fb_src` cookie value; the address itself is never stored |
| `message_key` | TEXT, nullable | `md5(normalised message)` for an accepted submission; null for a probe. This is the column BR9.8's repeat rule reads — without it the rule cannot tell "this caller sent this before" from "somebody once sent these words" |
| `accepted_at` | TIMESTAMPTZ | The clock the limit and the probe limit measure |

Child of `workspaces` with `ON DELETE CASCADE`, so deleting a workspace removes
its limit evidence with everything else (C6). A probe row is not a child of
anything, which is what makes `workspace_id` nullable.

**Why the same table carries probes.** An unmetered 404 path is a free lookup
oracle on an anonymous route, and it is also the enumeration path for the slug. A
nullable workspace is a smaller change than a second table, and it keeps the
cleanup in one place.

**Why a hash and not the address.** A rate limiter needs to recognise a repeat
caller; it does not need to know who that caller is (BR9.7).

## PublicSubmissionWindow — computed, not stored

The entity in the answer to the visitor: how many of the five slots are used and
how long until the next one frees.

| Attribute | Type | Derivation |
|---|---|---|
| `used` | integer | Rows for this workspace and caller hash in the last hour |
| `allowed` | integer | `PUBLIC_RATE_LIMIT_PER_HOUR`, default 5 |
| `retryAfterSeconds` | integer | Seconds until the event whose expiry brings the count **below** the limit; `0` when a submission is allowed. At exactly the limit that is the oldest event; above it (only reachable by a configuration change) it is the `count − limit`-th oldest. |

The sixth submission is refused, so a correctly configured workspace never has
`used` above `allowed`. The formula still names the general case because a
lowered limit must not produce a wrong wait.

## Acknowledgement — the response body

| Attribute | Type | Rule |
|---|---|---|
| `status` | string | Always `accepted` on `201` |

Nothing else. No record id, no workspace id, no counts: AC3.1.4 asks that the
response carry no workspace data, and a record id is a workspace fact — it also
lets a caller confirm whether a given text already exists.

## Relationships

```mermaid
erDiagram
    workspaces ||--o{ public_submission_events : "limits"
    workspaces ||--o{ feedback_records : "receives"
```

A text ER diagram, since this is a two-edge change: `workspaces` owns both
children, `public_submission_events` cascades from the workspace exactly as
`feedback_records` does, and no other entity is touched.

## What this Unit deliberately does not create

- **A membership or a session.** The visitor is not a user of the workspace; the
  submission is anonymous by design.
- **A second feedback table.** A public submission is a `FeedbackRecord`, so the
  next run analyses it with no extra pipeline (AC1.5.3).
- **A read path.** The route writes and acknowledges; it cannot return a record,
  a count or a theme (FR3.5).
