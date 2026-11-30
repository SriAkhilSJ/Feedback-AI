# Observability Design — u5-web-client

**Upstream:** `../nfr-requirements/observability-requirements.md` (NFR13.29–13.34),
`../functional-design/functional-spec.md`, `inception/requirements-analysis/requirements.md` (NFR4, NFR6),
`aidlc/spaces/default/memory/team.md` (Deployment > Post-deploy verification).

## The failure vocabulary

Every error a person sees is `<action> failed (<status>). Try again.` where `<action>` is one of
a fixed list — so a screenshot is a bug report:

```js
const ACTIONS = {
  dashboard:  "load the dashboard",
  feedback:   "load feedback",
  team:       "load the team",
  role:       "save the role",
  remove:     "remove the member",
  delete:     "delete the workspace",
  report:     "download the report",
  run:        "start the analysis",
};
```

When the API supplies a `message`, that sentence is shown instead — the API's wording is the
product's wording, and this Unit does not paraphrase a refusal.

## What the console may hold

| Allowed | Forbidden |
|---|---|
| the action and the status (`run failed (503)`) | any response body, record text, name, email, token |
| a state transition in development only (`dashboard: loading → populated`) | a `console.log(payload)` left behind |

The production build drops `console.debug`; a source assertion refuses `console.log` in
`frontend/src` outside the dev-only logger module.

## The report download's three states

```
idle → preparing (button disabled, "Preparing the report…")
     → downloading ("Downloading <server filename>…")
     → done (button back, a confirmation sentence)
     ↳ failed (button back, "<action> failed (<status>). Try again.")
```

Each has its own words because "nothing happened" is the most common complaint about downloads.
The filename shown is the server's, never one the client composed.

## Progress, without being chatty

The run screen polls every 5 s (BR12.13) and renders the stage in words plus the counts the API
returns. Between polls the last statement stays on screen with the time it was read, so a person
can tell "still working" from "stuck" without a spinner implying activity that is not happening.

## What an operator can learn from the browser alone

| Question | Where |
|---|---|
| Did the API refuse or did the client break? | the status in the sentence; the API logged the same call |
| Which action failed? | the fixed action list |
| Was it a cold start? | the 5 s sentence, then success or a 30 s timeout |
| Did a run stall? | the stage text and the poll interval |

## No instrumentation

No Sentry, no LogRocket, no analytics, no beacon (NFR13.31). The failure surface is the API's log
and the sentence on screen, and this Unit's job is to make the second one precise.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.29 | NFR-O1 |
| NFR13.30 | NFR-O2 |
| NFR13.31 | NFR-O3 |
| NFR13.32 | NFR-O4 |
| NFR13.33 | NFR-O5 |
| NFR13.34 | NFR-O6 |
