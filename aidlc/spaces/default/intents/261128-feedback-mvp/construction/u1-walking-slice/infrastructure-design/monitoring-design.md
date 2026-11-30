# Monitoring Design — u1-walking-slice

**Stage:** Infrastructure Design · **Unit:** U1 · **Date:** 2026-11-29

## What is monitored

| Signal | Source | Threshold | Action |
|---|---|---|---|
| API alive | Render health check on `/health` | host-level | Render restarts the instance |
| Database reachable | `/health` → `database_connected` from a real query | false | the person sees it on the next walkthrough and in the deploy check |
| Run outcome | the run record's terminal state | any `failed` | surfaced in the product with the cause and a retry |
| Stalled run | heartbeat older than 15 minutes | 15 min | marked failed by the poll or the next press |
| Provider errors | `run.provider_failed` log line | any | in-product message names the cause |

## What is deliberately not monitored

- No metrics collector, no APM, no alert channel: there is one operator and one product, and the product itself is where a failure appears.
- No synthetic checks: the walkthrough is the check, and it is run by the person whose deadline depends on it.

## The one signal that must never be faked

`database_connected` is computed from a query. A constructed client reporting healthy would defeat every other check here — that is why NFR9.1 exists and why the health probe is part of the verification command.
