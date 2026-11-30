# Monitoring Design — u5-web-client

**Upstream:** `../nfr-design/observability-design.md` (NFR13.29–13.34),
`../nfr-design/reliability-design.md`, `infrastructure-specification.md`,
`aidlc/spaces/default/memory/team.md` (Deployment > Post-deploy verification).

## There is no client-side monitoring. That is the design.

No analytics, no error tracker, no beacon (NFR13.31). What exists instead is a screen that
always says what failed and a post-deploy check that proves the bundle works.

| Signal | Where it comes from | What it answers |
|---|---|---|
| The failure sentence (`<action> failed (<status>). Try again.`) | the screen | which action failed, and whether the API refused |
| The API's own `[report]` / `[export]` / `[delete]` lines | the Render log | the server half of the same request |
| The 5 s cold-start sentence | the screen | whether the instance was asleep |
| The build's chunk assert | CI | whether the entry grew past its budget |
| The coverage gate | CI | whether the frontend still contributes to the floor |

A person reporting a problem quotes the sentence and the two halves meet in the log.

## The post-deploy check, extended

This Unit adds three steps after U4's report check, executed by hand from the deployed URL:

```
1. Open /                     → the landing renders; DevTools shows the 3D scene in its own chunk
2. Open /dashboard (signed in) → the six panels, or the empty state, within 3 s warm
3. Press Download PDF          → a file arrives with the server's filename
4. Resize to 320 px            → no horizontal scroll; the nav collapses to a menu
5. Keyboard-only pass          → sign-in, run analysis, download: every control reachable
```

A green build proves the bundle compiles; only these five prove the product works.

## Alarms

**None.** A static SPA with no telemetry has nothing to alarm on, and adding an alarm channel
would mean adding the beacon NFR13.31 forbids. The gate is the build and the check is the
person's walkthrough — the same posture as U1–U4.

## What is worth watching in the log anyway

| Line | Meaning | Action |
|---|---|---|
| a rising share of `503` on any route | the API is asleep or down, not the SPA | check Render |
| `outcome=failed reason=render` | a report failed server-side | U4's problem, surfaced here |
| `status=healthy` false on `/health` | the API is degraded | the deploy is not done |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.29 | NFR-O1 |
| NFR13.31 | NFR-O3 |
| NFR13.34 | NFR-O6 |

## Sources

- `../nfr-design/observability-design.md` for the failure vocabulary.
- `team.md` > Deployment > Post-deploy verification for the walkthrough rule.
