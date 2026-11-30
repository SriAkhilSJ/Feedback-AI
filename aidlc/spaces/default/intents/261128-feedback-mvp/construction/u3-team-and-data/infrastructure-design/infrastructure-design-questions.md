# Infrastructure Design Questions — u3-team-and-data

This Unit ships no new infrastructure beyond what the platform already runs: nothing
new in the environment, no queue, no bucket, no secret. What is genuinely open is how
the export behaves against the host it actually runs on, and how the one schema
migration reaches production.

## Q1. [Infrastructure] The largest export outlives the host's request timeout

The performance design sets the export ceiling at 50,000 records, which it measures at
up to ~160 seconds of streaming. A Render free web service, and any proxy in front of
it, can cut a single HTTP request well before that, so the biggest workspaces a
customer could own are exactly the ones that would fail — and they would fail as a
truncated download, which reads as a bug rather than a limit.

How should the export meet the host's request timeout?

- A. Keep 160 s and accept that the largest exports fail in production
- B. Cut the ceiling to what fits inside the host's timeout, and answer 413 past it
- C. Move the export behind a background job with a signed download link
- D. Keep the ceiling, and stream in a way the host tolerates (heartbeat/keep-alive)
- E. Raise the hosting tier so a long request is permitted
- X. Other (please specify)

[Answer]:

## Q2. [Infrastructure] The free instance sleeps, so a first export may exceed its budget

The free instance sleeps after 15 minutes of idle and takes roughly 30 seconds to wake.
An export that arrives on a sleeping instance pays that wake-up inside the same request
that is already streaming, which can push an otherwise acceptable export past the
host's limit.

What should we do about cold starts on the export path?

- A. Accept it — a slow first export is acceptable on a free tier
- B. Keep the instance warm with a scheduled ping
- C. Wake the instance before streaming, and start the export budget afterwards
- D. Nothing in this Unit; treat it as a platform-level concern for the whole API
- X. Other (please specify)

[Answer]:

## Q3. [Infrastructure] An export is expensive, and nothing limits how often it runs

Every export is two reads per 200-row page against Postgres. Nothing in the design
counts or limits how many a single workspace or person may request, so one client
looping the endpoint can consume the instance that serves everyone else.

Do you want a limit on export requests, and if so, where?

- A. No limit — this is a single-tenant-per-person tool and misuse is unlikely
- B. A per-user rate limit enforced in the API process
- C. A per-workspace concurrent-export cap (one export at a time)
- D. Both B and C
- X. Other (please specify)

[Answer]:

## Q4. [Operations] Where the two log lines survive, and what alerts on them

This Unit emits two structured lines — one per export outcome, one per workspace
delete — and nothing else. A Render free service keeps stdout logs only for a short
window, so a problem noticed the next morning has no history to read, and no alert
fires on a spike of `outcome=refused` or a run of `outcome=absent`.

How should these lines be retained and alerted on?

- A. stdout only — read them live when investigating; no retention, no alerts
- B. Keep stdout, and add alerts on refusal/absence spikes in the platform
- C. Ship the lines to an external log store so they outlive the host's window
- D. Nothing for this Unit; observability for the API is settled elsewhere
- X. Other (please specify)

[Answer]:
