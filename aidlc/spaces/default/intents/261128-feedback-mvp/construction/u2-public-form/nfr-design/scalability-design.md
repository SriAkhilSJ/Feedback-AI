# Scalability Design — u2-public-form

Requirements: NFR10.22–NFR10.26 (`../nfr-requirements/scalability-requirements.md`).

**Upstream:** `nfr-requirements/scalability-requirements.md` (NFR-SC1–SC5), `nfr-design/security-design.md`

## What grows, and what bounds it

| Object | Growth | Bound |
|---|---|---|
| `public_submission_events` | Rows written in the last hour, all workspaces | The global sweep on **every** request, admitted or refused (NFR-SC1) |
| Locks | One advisory lock per in-flight `(workspace, caller)` | Released at transaction end; two callers never contend |
| Work per request | One count, one `EXISTS`, two inserts, one sweep | Independent of how much history the workspace has |
| `feedback_records` (public) | Every accepted submission, forever | The rate limit, the repeat rule, and the door's closed default — **no server cap in v1** |

The last row is the one nobody can design away: an anonymous write on a paid
provider creates records that cost a model call each. The design's answer is
economic, not technical: five per network per hour, the door closed until an owner
opens it, and the owner able to close it again.

## Why no scheduled sweep

A cron on the free tier only runs while the instance is awake, and waking it to
delete rows costs more than the rows. Putting the sweep inside the request that is
already happening makes expiry a property of traffic: with no traffic the table
stops growing, which is the only case where stale rows do not matter.

## The closed door is the steady state

Because the door ships closed, the common request is a `404` that writes one probe
row. That path runs the same sweep, so the table's size follows the last hour of
**probing**, not the last hour of submissions. This is the case review-02 R-14
found unhandled and it is why the sweep sits before the count rather than after the
insert.

## Concurrency arithmetic

Ten concurrent submissions from one network, distinct messages:

```
request 1 → lock → count 0 → insert → commit
request 2 → waits → count 1 → insert → commit
…
request 5 → waits → count 4 → insert → commit
requests 6-10 → wait → count 5 → 429 with the expiry of row 1
```

The lock makes the count authoritative; the queue behind it costs a wait, not a
retry.
