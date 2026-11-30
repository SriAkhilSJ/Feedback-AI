# Monitoring Design — u2-public-form

**Upstream:** `nfr-design/observability-design.md`, `infrastructure-design/infrastructure-specification.md`, `inception/requirements-analysis/requirements.md` (NFR9)

No new monitoring infrastructure. The route's evidence is the log lines the NFR
Design already defines, plus one field on the health check the deployment already
probes.

## The three signals, and where they come from

| Signal | Source | Threshold worth acting on |
|---|---|---|
| The door is alive | `/health` `public_form` present and `status` `healthy` | Any `degraded` — the post-deploy gate fails |
| Real people are getting in | `outcome=accepted` per workspace | Zero over a day with `probe` traffic means the link is broken |
| Abuse | `outcome=rate_limited` and `outcome=probe` volume | A sustained burst on one workspace; the owner closes the door |

## `/health` (the deploy gate)

```json
{
  "status": "healthy | degraded",
  "database_connected": true,
  "public_form": { "salt_configured": true, "trust_proxy_configured": true }
}
```

| Field | Degrades `status` when |
|---|---|
| `salt_configured` | the salt is absent or under 32 bytes |
| `trust_proxy_configured` | `TRUST_PROXY_HEADERS` is absent or not exactly `1`/`0` |
| `database_connected` | the probe query fails (already existing) |

The block deliberately does not report whether the service-role key is present:
that tells a stranger whether writes will work. The route's own `503` covers it for
the operator, who is the only one who can see the logs.

## Log lines (from observability-design.md)

```
[public] outcome=accepted workspace=ws-… at=…
[public] outcome=repeat_suppressed workspace=ws-… at=…
[public] outcome=rate_limited workspace=ws-… wait=1800 at=…
[public] outcome=refused workspace=ws-… field=message at=…
[public] outcome=probe at=…
[public] outcome=unavailable at=…
```

No address, no hash prefix, no message, no name, no email. The correlation the
product needs is the workspace, which is safe to log because the operator already
owns it.

## What a deploy check should assert, in order

1. `/health` answers **200 only when healthy** — `status` must be `healthy`, and a
   `degraded` body must come back as `503` so `render.yaml`'s `healthCheckPath`
   fails the release instead of passing it (review-01 R-03). That needs a change in
   `main.py`, recorded as `D7`.
2. `public_form.salt_configured` and `public_form.trust_proxy_configured` are both
   `true`, **and** the deployment's `TRUST_PROXY_HEADERS` is exactly `1` — `0` is
   legal for a local run but behind Render's proxy it collapses every visitor into
   one bucket, so the production check requires `1` (review-01 R-07).
3. The table exists: `select 1 from public.public_submission_events limit 1`
   answers rather than `42P01` (review-01 R-02 — `/health` cannot see a missing
   migration, because `database_connected` probes `workspaces`).
4. **The door is open.** Against a workspace whose flag is true and whose slug is
   64 bits: `POST` answers `201 {"status":"accepted"}`, `feedback_records` gains one
   row and `public_submission_events` gains one `admitted` row.
5. **The door is closed.** Against a workspace with the flag false: `404`, and the
   record count is unchanged while one `request` row is written.

Step 4 is the one that matters most, and the earlier version of this check
omitted it: asserting only the refusal path is satisfied by a route that refuses
every visitor, which is the failure the check exists to catch (review-01 R-04).

## Alerts

None. One operator, one free instance, and a `/health` the deploy already reads. An
alert channel would be a service to configure and keep alive for a product whose
traffic is a handful of submissions a day. If the door is opened to real traffic,
the first alert to add is "`outcome=rate_limited` above N per hour for one
workspace", and it is named here so it is not rediscovered.

## Sources

- NFR9 (a health check that proves something) from `inception/requirements-analysis/requirements.md`.
- The outcome vocabulary from `nfr-design/observability-design.md`.
