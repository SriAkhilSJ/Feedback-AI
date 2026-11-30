# Frontend Components — u5-web-client

**Upstream:** `functional-spec.md` (S1–S7, the five states), `rules.md` (BR12.1–BR12.31),
`entities.md`, `../nfr-design/logical-components.md`,
`inception/domain-design/components.md` (WebClient).

The component inventory the functional design promised. Three groups: the shell, the primitives,
and the seven screens. Every screen is one route, one state value, one render.

```yaml
components:
  shell:
    - id: App
      file: frontend/src/App.jsx
      owns: the router, the session guard, the theme, the error boundary
      children: [DashboardLayout, Landing, PublicForm]
    - id: DashboardLayout
      file: frontend/src/layouts/DashboardLayout.jsx
      owns: the sidebar, the top bar, the workspace switcher, the mobile menu
  primitives:
    - id: StateBlock
      owns: the five states and one sentence each; loading | error | empty | partial | populated
    - id: Panel
      owns: a titled region with a fixed minimum height across its states
    - id: DataTable
      owns: the table shell, the header row, the empty body
    - id: WindowedList
      owns: the visible slice over a full array (themes, recommendations, trends)
    - id: Toast
      owns: the polite live region for confirmations
    - id: ErrorBoundary
      owns: a contained crash, with Reload
  screens:
    - id: SignIn
      route: /signin
      states: [loading, error, populated]
    - id: WorkspaceSetup
      route: /setup
      states: [error, populated]
    - id: Dashboard
      route: /dashboard
      states: [running, loading, error, empty, partial, populated]
    - id: Feedback
      route: /feedback
      states: [loading, error, empty, populated]
    - id: Team
      route: /team
      states: [loading, error, populated]
    - id: PublicForm
      route: /f/:slug
      states: [error, populated]   # unauthenticated, no shell
    - id: ReportPanel
      route: /reports
      states: [idle, preparing, downloading, done, failed]
```

## The interaction rules that bind the components

| Rule | Where it lives | What it prevents |
|---|---|---|
| One state value per screen, computed before render | `useResource` + `StateBlock` | a spinner over stale numbers, and a blank screen |
| `running` beats every other state | `Dashboard` | the previous run's figures showing during a new run (BR12.14) |
| Every control that changes data disables itself while the call runs, and restores on failure | the control's own component | a double submit, and a value that stays changed after a refusal |
| Every role-gated control is absent for a role the API would refuse | `Team`, `Dashboard`, `ReportPanel` | offering an action that answers `403` |
| Every list either pages or windows | `Feedback`, `WindowedList` | a screen that freezes at 500 rows |

## Accessibility, per component

| Component | Obligation |
|---|---|
| `StateBlock` | the loading state has `role="status"`; the error state has `role="alert"`; the empty state is a sentence, not an image |
| `WindowedList` | keyboard scrollable, `tabindex="0"`, an `aria-label` naming the list, `aria-rowcount` reflecting the full array |
| `Dashboard` run bar | `aria-live="polite"` while a run streams, and a `aria-valuenow` on the progress bar |
| `Toast` | `role="status"`, polite, dismissed after 5 s and never the only carrier of a failure |
| Every control | a visible focus ring, a 44 px minimum target, and a label that is not a placeholder |
| Every screen | no horizontal scroll at 320 px; tables scroll inside their own container |

## What is deliberately absent

- **No modal library, no form library, no icon library.** Four controls and a dialog do not need
  a dependency, and each one is a second visual language.
- **No `dangerouslySetInnerHTML`.** One way to render text, and it is React's.
- **No demo fixtures.** A screen imports no sample data; the test files own the fixtures.

## Test surface this inventory creates

| Layer | Tools | Example |
|---|---|---|
| state function | `vitest` | `stateFor({ running: true, payload: stale })` is `running` |
| primitive | `vitest` + `@testing-library/react` | `StateBlock` renders exactly one marker |
| screen | `vitest` + `jsdom`, stubbed `fetch` | a member's Team screen has no invite, no delete |
| walkthrough | `playwright` + `@axe-core/playwright` | sign in → dashboard → report → contrast and 320 px |
