# Observability Design — u2-public-form

Requirements: NFR10.35–NFR10.42 (`../nfr-requirements/observability-requirements.md`).

**Upstream:** `nfr-requirements/observability-requirements.md` (NFR-O1–O8), `nfr-design/security-design.md`

## One line per outcome, and nothing that identifies a person

```python
logger.info(
    "[public] outcome=%s workspace=%s at=%s",
    outcome,                       # accepted | repeat_suppressed | rate_limited | refused | probe | unavailable
    workspace_id or "-",
    iso_now(),
)
```

| Field | Present | Absent, deliberately |
|---|---|---|
| `outcome` | always | — |
| `workspace` | `-` when there is none | — |
| `at` | always | — |
| `field` | only on `refused` | the value that failed |
| `wait` | only on `rate_limited` | — |
| caller address, caller hash, any prefix of it | — | **never** — an 8-hex prefix over IPv4 is invertible and permanent |
| message, name, email | — | never |

The consequence, stated: two refusals cannot be tied to one person in the log. That
is the price of not keeping a pseudonymous record of who complained, and the
per-network limit already does the correlation the product needs.

## What the six outcomes mean

| `outcome` | Means | The signal it feeds |
|---|---|---|
| `accepted` | A record and an event were written | Volume per workspace |
| `repeat_suppressed` | Same network, same text, inside the window | A bot reposting; also a legitimate double-click |
| `rate_limited` | Window full; the wait is real | Abuse, or a popular link |
| `refused` | Validation said no; `field` names why | Are we refusing real people? |
| `probe` | 404 — unknown, closed or weak slug | Enumeration |
| `unavailable` | Config missing or database down | The route is dead; `/health` agrees |

## `/health` (NFR-O4)

```json
{
  "status": "healthy | degraded",
  "database_connected": true,
  "public_form": { "salt_configured": true, "trust_proxy_configured": true }
}
```

`status` becomes **`degraded`** when either setting is missing, so the post-deploy
check the team already runs fails instead of passing a dead route. The block stops
there: it does not report whether the service-role key is present, because telling
a stranger whether writes will work is a gift.

## What is deliberately not instrumented

| Idea | Why not |
|---|---|
| Prometheus counters | Not in the topology; a free tier with no scraper |
| Per-caller metrics | They would rebuild the pseudonym the logs refuse to keep |
| Timing histograms in the app | The one number that matters (cold start) is the platform's |
| An alerting integration | v1 has one operator and a dashboard; a log line plus `/health` is the budget |

## Reading an incident from these lines alone

| Question | Answer |
|---|---|
| Is the door alive? | `accepted` or `probe` lines appearing, and `/health` `healthy` |
| Is it misconfigured? | `/health` `degraded`, and `unavailable` lines |
| Is someone enumerating? | A burst of `probe` for one workspace |
| Is someone abusing a link? | `rate_limited` repeatedly for one workspace |
| Are real people being refused? | `refused` with a `field` that should not occur (`message` in volume means the masking guard is too strict) |
