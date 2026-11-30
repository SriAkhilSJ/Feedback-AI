# Reliability Design — u5-web-client

**Upstream:** `../nfr-requirements/reliability-requirements.md` (NFR13.16–13.23),
`../functional-design/functional-spec.md` (the five states, S3),
`../functional-design/rules.md` (BR12.13, BR12.14), `inception/contract-design/contract-summary.md` (C1).

## One state machine, computed before render

```js
// every screen: one value, never two
const state =
  running      ? "running"      // BR12.14: a run replaces the panels
  : pending    ? "loading"
  : error      ? "error"
  : isEmpty    ? "empty"
  : isPartial  ? "partial"
  : "populated";
```

`running` is first on purpose. During a run the screen shows the progress and **nothing else** —
not the previous run's metrics, not its themes, not a dimmed copy. When the run ends the screen
recomputes and lands on `populated` for the new run. A person never reads last run's figures as
this run's, which is the rule the person gave in U3 and the first version of this design had
backwards.

## The states, per screen

| Screen | loading | error | empty | partial | populated |
|---|---|---|---|---|---|
| Dashboard | skeletons in the panels' shape | API sentence + Retry | "Run analysis to see results" + control (or who can) | trends say "nothing to compare yet" | both views, metrics, recommendations |
| Feedback | skeleton rows | sentence + Retry | "No feedback yet" | fewer rows than the total | one page of rows |
| Team | the session's own row | sentence + Retry | never (a workspace has an owner) | — | the member list |
| Reports | three download states | sentence + Retry | `409` read as "run analysis first" | — | two buttons enabled |
| Public form | the form itself (no fetch) | field errors, values kept | — | — | confirmation |

## The waits, and what each one says

| Wait | Sentence | Bound |
|---|---|---|
| a fetch in flight | the screen's skeleton, no words | — |
| 5 s and no first byte | "The analysis service may be waking up. This can take up to 30 seconds." | 5 s to appear |
| 30 s | "That took too long. Try again." + Retry | the abort — C1's SPA→API ceiling, applied to every call including a report request. A report slower than 30 s is a cold instance, and the sentence says so rather than the timeout stretching to fit |
| a run streaming | "Analysing: <stage> — <n> of <m> records" | 5 s per update |
| a failed write | the API's sentence, the control re-enabled, the old value restored | — |

## The retry rule

One request per click. No automatic retry of a **failed** request, no exponential backoff, no
queue: a sleeping free instance is woken by the first request, and a second one two seconds
later only competes with it. The person's Retry is the retry.

The 5 s progress poll is not a retry — it is a different loop, started by a run, and BR12.13 owns
its interval. That distinction is written here because a reviewer read "no automatic retry" as
contradicting the poll.

## Nothing is invented

A source assertion over `frontend/src` refuses any import of a fixture, a sample constant or a
`demo` module from a screen. The only place a demo value may exist is a test file. This intent
exists because the previous build showed figures it had not fetched; the rule survives as a
build-time check rather than a good intention.

## A crash is contained

One `ErrorBoundary` at the shell and one per screen region. A thrown render shows the boundary's
sentence and a Reload control; the shell, the navigation and the session survive. A test throws
inside a panel and asserts the others still render.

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
