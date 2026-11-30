# Logical Components — u5-web-client

**Upstream:** `../functional-design/functional-spec.md`, `../functional-design/frontend-components.md`,
`../nfr-requirements/tech-stack-decisions.md` (TS-U5-1 to TS-U5-10),
`inception/domain-design/components.md` (WebClient), `inception/contract-design/contract-summary.md` (C1–C4, C9).

## Six screens, five primitives, one client

```
                 ┌──────────────────── App shell (router, guard, theme) ────────────────────┐
                 │                                                                          │
  /signin        │  SignIn ─────────┐                                                       │
  /setup         │  WorkspaceSetup ─┤                                                       │
  /dashboard S3  │  Dashboard ──────┤                                                       │
  /feedback  S4  │  Feedback ───────┼──► useResource(action)  ──► states: running|loading|  │
  /team      S5  │  Team ───────────┤        │                   error|empty|partial|       │
  /f/:slug   S6  │  PublicForm ─────┤        │                   populated                  │
  (report)   S7  │  ReportPanel ────┘        │                                            │
                 │                           ▼                                              │
                 │                    api client (fetch + auth + timeout + error envelope)   │
                 └──────────────────────────────────────────────────────────────────────────┘
                                  primitives: Panel · Table · WindowedList · StateBlock · Toast
```

## The primitives, and why exactly these five

| Primitive | Owns | Used by |
|---|---|---|
| `api client` | base URL, the session's bearer, `AbortController` timeouts (30 s / 60 s), the error envelope | every screen |
| `useResource(action)` | one fetch, one state value, one Retry | every screen |
| `WindowedList` | the visible slice over the full array | themes, recommendations, trends |
| `StateBlock` | the five states, with one sentence each | every screen |
| `Panel` / `Table` / `Toast` | layout, the table shell, the announcement | everywhere |

`useResource` is the piece that makes the reliability requirements structural: a screen cannot
forget a state, because the hook returns exactly one and `StateBlock` renders exactly one.

## What each screen owns, and what it must not

| Screen | Owns | Must not |
|---|---|---|
| SignIn / Setup | the two unauthenticated flows | read a workspace |
| Dashboard | run control, five states, the windowed theme lists | compute a figure |
| Feedback | one page of records + paging | fetch all records to filter |
| Team | the caller's row, role/remove controls when rows exist, delete dialog | invent a member row |
| PublicForm | the unauthenticated form and its field errors | read a token or send `X-Workspace-Id` |
| ReportPanel | three download states, the server's filename | compose a filename |

## The seams, and what each one makes testable

| Seam | Test without |
|---|---|
| `compose`-style pure state function per screen (`stateFor(payload, pending, error)`) | a browser — `vitest`, a plain object |
| `api client` behind one module | a server — a stubbed `fetch` |
| primitives | a route — `@testing-library/react` |
| the shell | a session — a fake context |

That is what lets this Unit add `vitest` and reach the coverage floor: four of the five layers
test in `jsdom`, and only the walkthrough needs `playwright`.

**The runner, concretely:** `vitest` + `@vitest/coverage-v8` (the provider — `vitest --coverage`
refuses without it), `@testing-library/react`, `jsdom`, `playwright`, `@axe-core/playwright`.
The gate is one command, and it is the one Build and Test runs:

```
npm run test:coverage   # vitest run --coverage, thresholds: lines 80, functions 80
python -m pytest backend/tests --cov=backend/app --cov-fail-under=80
```

Both must pass before a merge, which is how "whole-repository 80%" stops being a phrase.

## The one file that talks to the network

`frontend/src/lib/api.js`. Everything else imports it. It is where the bearer comes from the
session, where the 30 s / 60 s timeouts live, and where the error envelope becomes an `Error`
with `status` and `message` — so no screen parses a response shape twice.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.16 | NFR-RL1 |
| NFR13.29 | NFR-O1 |
| NFR13.24 | NFR-SC1 |
| NFR13.42 | TS-U5-8 |
