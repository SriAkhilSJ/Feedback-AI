# Business Rules — u2-public-form

BR9 covers the one unauthenticated write in the product. It continues U1's
numbering; BR1–BR8 are settled and are referenced, never restated.

Revision 2 answers review-01. Three rules changed shape: admission is atomic
(BR9.4), identity is honest about what the door can and cannot dedupe (BR9.8), and
a message the analysis would refuse is refused here instead (BR9.11).

```yaml
rules:
  - id: BR9.1
    statement: A submission belongs to the workspace named in its page URL, and only that workspace.
    category: constraint
    applies_to: PublicSubmission
    trigger: A public submission arrives
    logic: IF the slug resolves to a workspace whose settings allow public submissions THEN use it; ELSE answer 404 and write nothing
    violation: a submission is never attributed to a workspace the page did not name
    source: FR3.1, FR3.5, AC3.1.3

  - id: BR9.2
    statement: The message is required; name, email and rating are optional.
    category: validation
    applies_to: PublicSubmission
    trigger: A public submission arrives
    logic: IF the trimmed message is at least 1 and at most MAX_FEEDBACK_TEXT_CHARS characters THEN accept; ELSE refuse 400 naming the field, keeping every other field as sent
    violation: an empty or oversized message is never stored
    source: FR3.2, AC3.1.2

  - id: BR9.3
    statement: A name and an email are stored beside the message, never inside it.
    category: constraint
    applies_to: PublicSubmission
    trigger: A submission is stored
    logic: IF name or email were provided THEN write them to customer_name and submitter_email, each capped at 320 characters, and put only the message in text; ELSE write the message alone
    violation: the analysed text is the visitor's message and nothing else
    source: FR3.3, AC3.2.2

  - id: BR9.4
    statement: Five submissions per caller per workspace per rolling hour, admitted atomically; the sixth is refused.
    category: policy
    applies_to: PublicSubmissionEvent
    trigger: A submission passes validation
    logic: IN ONE DATABASE TRANSACTION, holding an advisory lock on (workspace, caller): count the events inside the last hour, and IF fewer than PUBLIC_RATE_LIMIT_PER_HOUR THEN insert the event and the record and answer accepted; ELSE insert nothing and answer 429 with the seconds until the count would drop below the limit
    violation: concurrent requests can never admit a sixth, and the wait is the real wait
    source: FR3.4, AC3.3.1

  - id: BR9.5
    statement: The response is an acknowledgement and carries no workspace data.
    category: constraint
    applies_to: Acknowledgement
    trigger: A submission is accepted
    logic: IF the submission was stored THEN answer 201 with status accepted and nothing else
    violation: the public route is not a read path
    source: FR3.5, AC3.1.4

  - id: BR9.6
    statement: The public route creates no session and no membership.
    category: constraint
    applies_to: PublicSubmission
    trigger: A submission arrives
    logic: IF a bearer token or workspace header accompanies the request THEN ignore both and resolve the workspace from the slug alone
    violation: a visitor never becomes a member, and a signed-in caller gains nothing
    source: FR3.5, NFR1

  - id: BR9.7
    statement: The caller's limit is keyed by the address network, and nothing the caller presents can create a bucket.
    category: constraint
    applies_to: PublicSubmissionEvent
    trigger: A submission arrives
    logic: SET caller_hash = sha256(salt + network) where network is the IPv6 /64 or the IPv4 address; read no cookie and set none; never store the address itself
    violation: a caller cannot reset their bucket by clearing a value they supplied, and no personal address is written for a limit to work
    source: FR3.4, BR8.3, review-02 R-19

  - id: BR9.8
    statement: The door suppresses a repeat from the same caller and says what it cannot cover.
    category: calculation
    applies_to: FeedbackRecord
    trigger: A validated submission arrives inside a free window
    logic: IF the same caller submitted the same normalised message to this workspace inside the window THEN answer 201 accepted and store nothing new; ELSE store the record
    violation: five identical bot messages cost one model call, not five, and a different visitor writing the same words is stored because the key is caller plus message, not message alone
    source: FR2.1, AC1.5.3

  - id: BR9.9
    statement: A malformed email is refused by name, and only when one was sent.
    category: validation
    applies_to: PublicSubmission
    trigger: A submission arrives with an email
    logic: IF the email parses as an address of at most 320 characters THEN store it; ELSE refuse 400 with field email
    violation: an unusable address is never stored as if it were one
    source: FR3.2

  - id: BR9.10
    statement: An unknown slug is answered before anything is measured, and that probe is itself metered.
    category: policy
    applies_to: PublicSubmission
    trigger: A public request arrives
    logic: IF the slug is unknown THEN answer 404, consume no workspace slot, and count the probe against a per-caller probe limit of PUBLIC_PROBE_LIMIT_PER_HOUR; ELSE validate the body
    violation: a typo in a link never spends a visitor's allowance, and the route is not an unmetered lookup oracle
    source: FR3.1, BR9.1

  - id: BR9.11
    statement: A message the analysis would refuse is refused at the door.
    category: validation
    applies_to: PublicSubmission
    trigger: A submission passes the length check
    logic: IF masking the message leaves an identifier the analysis guard would reject THEN refuse 400 with field message and a sentence saying why; ELSE store it
    violation: one anonymous message can never make every later run fail, because it never becomes a record
    source: FR3.5, BR3.6, BR3.7

  - id: BR9.12
    statement: The anonymous door requires a 64-bit identifier and is closed until an owner opens it.
    category: constraint
    applies_to: Workspace
    trigger: A public page is requested, or an owner changes the setting
    logic: IF the workspace has opted in AND its slug carries a 64-bit suffix from the current generator THEN serve the page; ELSE answer 404 — for every workspace that exists today, because their slugs carry 24 bits and the door is closed until the owner regenerates the link AND opts in
    violation: the only anonymous write cannot be reached by guessing a common name, and no existing workspace is exposed by this Unit shipping
    source: FR3.5, BR7.4
```

## Rules summary

| Group | Rules | Covers |
|---|---|---|
| Workspace binding | BR9.1, BR9.12 | FR3.1, FR3.5 |
| Validation | BR9.2, BR9.9, BR9.11 | FR3.2, BR3.6 |
| Privacy | BR9.3, BR9.7 | FR3.3, BR8.3 |
| Rate limit | BR9.4, BR9.10 | FR3.4 |
| Response shape | BR9.5, BR9.6 | FR3.5, NFR1 |
| Intake parity | BR9.8 | FR2.1, AC1.5.3 |

## Order of enforcement

1. Resolve the slug and the door's setting (BR9.1, BR9.12) — 404 before a slot.
2. Validate the body: message, email, masked-form safety (BR9.2, BR9.9, BR9.11).
3. Admit atomically: count, insert event, insert record (BR9.4, BR9.8).
4. Acknowledge (BR9.5).

A refused submission consumes no slot. Only a stored submission consumes one.

## What is borrowed, not restated

| Rule | Owner | How this Unit uses it |
|---|---|---|
| BR1.3 rating outside 1–5 is absent, not fatal | U1 | The same parse; the public door never refuses a submission over a rating |
| BR3.6/BR3.7 only `text` reaches the model | U1 | Structural; BR9.11 is the door's own check of the same guard |
| BR7.3 an unknown workspace is 404, never 403 | U1 | The same shape of refusal, also used when the door is closed |
| BR8.3 no personal data in logs or messages | U1 | The address is hashed before it is stored or logged |
| BR2.1 content-derived dedupe | U1 | CSV only; the public door's repeat rule is BR9.8, and the difference is stated in the spec |

## Cross-unit dependency this design creates

**U1 must stop one record failing a whole run.** BR9.11 keeps this door from
creating such a record, but a CSV import can still contain one, and today
`runs._execute` fails the entire run when `build_payload` refuses a single
payload. The systemic fix — skip the record, count it, continue — belongs to the
run worker, not to this route. Recorded in `traceability.json` as `D1` and it must
land before this Unit is called done, because BR9.11 is only a door-level guard.
