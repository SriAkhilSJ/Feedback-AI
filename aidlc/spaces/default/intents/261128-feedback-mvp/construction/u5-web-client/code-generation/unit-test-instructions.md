# Unit Test Instructions — u5-web-client

**Strategy:** Standard. **Methodology:** custom (scenarios first, then the layer, then its tests).
**Runner:** added by this Unit — there is none today.

**Unit-scoped command:**

```
npm run test:coverage    # vitest run --coverage, jsdom, 80% lines and functions
```

**Walkthrough:**

```
npm run test:e2e         # playwright, against a local build and the deployed API
```

## The scenarios, written before the work

| # | Given | When | Then |
|---|---|---|---|
| S1 | no session | `/dashboard` is opened | the sign-in screen, no shell, no fetch |
| S2 | an expired token | any screen fetches | sign-in with "your session expired" and no stale workspace |
| S3 | a run is in progress | the dashboard is open | the panels are **absent**, the progress is shown, and no previous figure is on screen (BR12.14) |
| S4 | the run completes | the stream ends | the panels return, populated from the new run |
| S5 | an all-null metrics payload | the dashboard renders | every figure reads "n/a"; none reads 0 |
| S6 | a neutral-only run | the dashboard renders | CSAT reads `0.0%` — a measurement, distinguishable from S5 |
| S7 | a payload whose record text is `<img src=x onerror=alert(1)>` | the feedback list renders | the text appears as characters; no `img` element exists |
| S8 | a member | `/team` renders | no invite form, no delete control; the leave control is offered |
| S9 | an owner | the delete dialog is opened | Confirm is disabled until the slug is typed exactly |
| S10 | a 500 from the API | any screen loads | the API's sentence, a Retry, and the rest of the screen intact |
| S11 | a pending request for 5 s | the dashboard loads | the cold-start sentence appears; the request is not abandoned before 30 s |
| S12 | a report requested | the panel is used | preparing → downloading → done, and the filename is the server's |
| S13 | 500 themes | the dashboard renders | the DOM stays under ~300 nodes and every theme is reachable by scrolling |
| S14 | 200 feedback records | the list renders | one page, paged controls, no full fetch |

## Layers and files

| Layer | File | Runner |
|---|---|---|
| state function per screen | `src/**/state.test.js` | vitest |
| primitives | `src/components/*.test.jsx` | vitest + testing-library |
| screens | `src/pages/*.test.jsx` | vitest + jsdom, stubbed `fetch` |
| the API client | `src/services/api.test.js` | vitest, stubbed `fetch` |
| walkthrough | `e2e/walkthrough.spec.js` | playwright + axe |

## Rules

- Every test file covers a happy path plus at least two error or edge cases.
- No test that passes with the behaviour deleted: the role tests and the run-state test are the
  two that must be shown to fail when the rule is removed.
- The coverage threshold is raised as tests land, never lowered to make a step pass.
- `check.ps1` runs the same command, so a green local run means a green pipeline.
