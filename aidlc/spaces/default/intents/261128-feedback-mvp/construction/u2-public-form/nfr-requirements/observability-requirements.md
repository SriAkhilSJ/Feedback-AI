# Observability Requirements — u2-public-form

**Upstream:** `functional-design/functional-spec.md` (Failure paths, Data), `functional-design/rules.md` (BR9.4, BR9.7, BR9.10), `inception/requirements-analysis/requirements.md` (NFR9), `inception/contract-design/contract-summary.md` (C2)

An anonymous route is exactly where you cannot ask the caller what happened, so the
logs are the only witness. They must be useful without becoming the leak.

| ID | Requirement | Target | Why |
|---|---|---|---|
| NFR-O1 | One log line per outcome, at a fixed level | `accepted`, `repeat_suppressed`, `rate_limited`, `probe`, `refused` — each with the workspace id, the decision and, where a field caused it, the field **name** | The five outcomes are the whole state machine; anything else is noise |
| NFR-O2 | No message, no name, no email **and no caller key** in a log line | Only the decision and, where a field caused it, the field name. **No hash prefix at all** (review-01 R-09: an 8-hex prefix over a 2^32 IPv4 space is invertible, and a stable prefix links a person across lines) | A refusal must not become a reflection channel, and a log is a permanent copy |
| NFR-O3 | Correlation comes from the workspace and the moment, not from the caller | `workspace` and an ISO timestamp on every line | Enough to reconstruct a sequence without identifying anyone |
| NFR-O4 | `/health` reports the route's own configuration, and a missing one **degrades** the top-level status | `public_form: {salt_configured, trust_proxy_configured}`; **`status` becomes `degraded` when either is missing**, so the deploy gate in team.md fails rather than passing a dead route (review-01 R-17). No key-type boolean: whether writes work is not a stranger's business | A gate that passes while the route is dead is worse than no gate |
| NFR-O5 | Refusals are countable without parsing prose | A structured field `outcome` on every line, never only in the text | The first question in an incident is "are people being refused?" |
| NFR-O6 | A repeat is logged distinctly from an accepted submission | `repeat_suppressed` | Otherwise a bot's five identical messages look like five successes |
| NFR-O7 | A probe burst is visible **without identifying the caller** | `probe` lines carry the workspace (or `-`) and the time only; the burst is the signal, counted per workspace per interval (review-02 R-09: no caller hash in any log line) | Enumeration looks like nothing at all at the record level |
| NFR-O8 | No new metrics infrastructure | Log fields only, plus `/health` | A free tier; Prometheus is not in the topology |

## The line this Unit will emit

```
INFO app.routes.public [public] outcome=accepted workspace=ws-… at=2026-11-29T09:52:11Z
INFO app.routes.public [public] outcome=rate_limited workspace=ws-… wait=1800 at=…
INFO app.routes.public [public] outcome=refused workspace=ws-… field=message at=…
INFO app.routes.public [public] outcome=probe at=…
```

`workspace=-` for a probe, because there is no workspace to name. **Nothing in
these lines identifies the caller** — not the address, not a prefix of its hash.
The cost is that two refusals from the same person cannot be tied together; the
benefit is that the log is not a pseudonymous record of who complained.

## What an operator can answer with these lines alone

| Question | Answered by |
|---|---|
| Are visitors reaching the door? | `probe` versus `accepted` per workspace |
| Is someone abusing it? | A burst of `rate_limited` for one workspace, and `probe` volume |
| Are we refusing legitimate people? | `refused` with its field |
| Is a bot reposting? | `repeat_suppressed` |
| Is the route misconfigured? | `/health` reporting `degraded`, and a `503` outcome |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR10.35 | NFR-O1 |
| NFR10.36 | NFR-O2 |
| NFR10.37 | NFR-O3 |
| NFR10.38 | NFR-O4 |
| NFR10.39 | NFR-O5 |
| NFR10.40 | NFR-O6 |
| NFR10.41 | NFR-O7 |
| NFR10.42 | NFR-O8 |

## Sources

- NFR9 (a health check that proves something) from
  `inception/requirements-analysis/requirements.md`.
- BR9.7 (address never stored) and BR9.10 (probes metered) from
  `functional-design/rules.md`.
