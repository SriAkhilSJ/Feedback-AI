# Reliability Requirements — u5-web-client

**Upstream:** `../functional-design/functional-spec.md` (the five states, S3's live-run rule),
`../functional-design/rules.md` (BR12.1–BR12.14), `inception/requirements-analysis/requirements.md`
(FR5.4, NFR6), `inception/contract-design/contract-summary.md` (C1–C4).

The browser is where every backend truth becomes a sentence someone reads. The reliability
question is therefore: **can a screen ever show something that is not true** — an old run's
figures during a new run, a spinner over stale numbers, a "0" where the API said "not measured",
a success after a failure.

| ID | Requirement | Target | Why | Verified by |
|---|---|---|---|---|
| NFR13.16 | The five states are exclusive and ordered | For every screen: in-progress → loading; fetch failed → error; payload empty → empty; some panels present → partial; else populated. Never two at once, never none | A screen with no state is a blank screen; a screen with two is a lie | A test per screen asserting the state for each of the five inputs, and that the rendered output carries exactly one state marker |
| NFR13.17 | During a run, no previous result is on screen | The moment a run starts, the panels are replaced by progress; when it ends, the panels return | The person said it plainly: *"until the streaming ends, I don't want to see the output."* A run in progress is a different fact from the last completed run | A test that starting a run unmounts the metric, loved, complaint, recommendation and trend panels, and that they return populated once the run completes |
| NFR13.18 | A null figure renders `n/a`, never `0` | The API's `null` becomes "n/a" with the same sentence the report uses; a real `0` renders as `0` | "CSAT 0%" is a business claim; "not measured" is a fact | Tests over an all-null payload and a neutral-only payload, asserting both render differently |
| NFR13.19 | A failed fetch is retryable and names the cause | The error state renders the API's sentence (never a stack), a Retry control, and keeps the screen's other content | A refresh that loses the page is worse than the error it reported | A test that a 500 payload renders its `message` and that Retry re-issues exactly one request |
| NFR13.20 | The session's absence and its expiry are different screens | No session → sign-in; an expired token → sign-in with "your session expired", keeping no stale workspace | A silent bounce to sign-in reads as data loss | Two tests with a cleared session and with a rejected token |
| NFR13.21 | A cold API says so instead of looking hung | After **5 s** without a first byte, the cold-start sentence (BR12.13's own timing); the request is abandoned at **30 s** for reads and **60 s** for a report download (this Unit's own bound for a download; C4 states none) | The free instance sleeps for 15 minutes and takes ~30 s to wake; the sentence and the ceiling must be the ones the design already fixed, not new ones | A test that the sentence appears at 5 s with a pending request, that a read times out at 30 s and a report at 60 s |
| NFR13.22 | Nothing is invented when the API is silent | No demo rows, no placeholder figures, no optimistic value the API did not return; an optimistic control reverts on failure and says why | This intent exists because the previous build showed plausible data it had not fetched | A source assertion that no fixture or sample constant is imported by a screen, and U3's/U4's tests as the authority for what the API returns |
| NFR13.23 | A crash is contained | One error boundary per screen region; a thrown render shows the API-less fallback with a reload, never a white page | One bug should not cost the whole session | A test that a child throwing renders the boundary's message and that the shell survives |

## The one rule that is a product rule, not an NFR

BR12.14 / NFR13.17 is the person's instruction, restated. It is repeated here because a
reliability requirement that contradicts a business rule is worse than a missing one, and
because the first version of this design had it backwards — the review caught it, and
`functional-spec.md` now says the opposite of what it said then.

## What this Unit does not promise

- **Offline behaviour.** There is none: no service worker, no cached payload. A reload is the
  recovery.
- **A retry loop.** One retry on a person's click; no automatic backoff that would multiply
  requests against a sleeping instance.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.16 | NFR-RL1 |
| NFR13.17 | NFR-RL2 |
| NFR13.18 | NFR-RL3 |
| NFR13.19 | NFR-RL4 |
| NFR13.20 | NFR-RL5 |
| NFR13.21 | NFR-RL6 |
| NFR13.22 | NFR-RL7 |
| NFR13.23 | NFR-RL8 |

## Sources

- FR5.4's five states and NFR6 from `inception/requirements-analysis/requirements.md`.
- The person's live-run instruction, recorded in U3's checkpoint and now in BR12.14.
- The free instance's sleep and wake from `team.md` > Deployment.
