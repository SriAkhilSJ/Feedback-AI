# Wireframes — Rough Mockups

**Stage:** Rough Mockups · **Date:** 2026-11-28 · **Fidelity:** low (structure and states, no visual design)
**Upstream:** `ideation/intent-capture/intent-statement.md`, `ideation/scope-definition/scope-document.md`, `ideation/scope-definition/intent-backlog.md`, and the constraints in `ideation/feasibility/constraint-register.md` (C-04, C-06, C-07, C-12).

Structure follows the existing application's screens; the visual style is refreshed into a modern dashboard (`rough-mockups-questions.md` Q1 B). Desktop and mobile web are both supported (Q2 A), with WCAG 2.1 AA as the baseline (Q3 default). The run button sits on the dashboard and the summary leads with top-good and top-bad as equal panels (Q4 confirmed default).

Each screen carries its own accessibility line: heading level, landmark regions, and keyboard entry point.

## Screen 1 — Sign in / Sign up

```
+--------------------------------------------------------------+
|  Feedback AI                             [Sign in] [Sign up]  |
+--------------------------------------------------------------+
|   Sign in to your workspace                                  |
|   Email      [_______________________________]               |
|   Password   [_______________________________]  [Show]       |
|   [ Sign in ]                                                |
|   No account? Create a workspace →                           |
|   ! Email or password is incorrect. Check both and try       |
|     again.                                                    |
+--------------------------------------------------------------+
```

- **States:** default, submitting (button spinner, disabled), error, success (redirect).
- **Accessibility:** `h1` "Sign in to your workspace"; header and main landmarks; keyboard entry at the email field; error announced via `aria-live="polite"`.

## Screen 2 — Create workspace

```
+--------------------------------------------------------------+
|  Feedback AI                                       [Account] |
+--------------------------------------------------------------+
|   Create your workspace                                      |
|   Business name  [___________________________]               |
|   Your role      Owner (fixed for the creator)               |
|   [ Create workspace ]                                       |
|   i You can invite team members afterwards.                  |
+--------------------------------------------------------------+
```

- **States:** default, validation error (name required, max length), submitting, success.
- **Accessibility:** `h1` "Create your workspace"; header, main, footer landmarks; keyboard entry at the business-name field; error tied with `aria-describedby`.

## Screen 3 — Dashboard (default landing; the run button lives here)

```
+--------------------------------------------------------------+
| Feedback AI   [Dashboard] [Feedback] [Team]      [Account]   |
+--------------------------------------------------------------+
| Workspace: Acme Inc            Last updated: 14:02           |
+--------------------------------------------------------------+
| Feedback folder: no folder chosen yet                        |
| [ Choose folder ]  [ Run analysis ]   Status: Idle           |
+--------------------------------------------------------------+
|  Satisfaction                                                |
|  +-------------+  +-------------+  +---------------------+   |
|  | CSAT  72%   |  | NPS   +18   |  | Sentiment  0.31     |   |
|  | sentiment-  |  | sentiment-  |  | derived             |   |
|  | derived     |  | derived     |  |                     |   |
|  +-------------+  +-------------+  +---------------------+   |
+--------------------------------------------------------------+
|  What customers loved        |  What customers complained   |
|  (top-good)                  |  about (top-bad)             |
|  +-------------------------+ |  +-------------------------+ |
|  | 1. Fast support    (24) | |  | 1. Slow checkout   (31) | |
|  | 2. Easy setup      (18) | |  | 2. Missing refunds (27) | |
|  | 3. Friendly staff  (12) | |  | 3. Login issues    (19) | |
|  +-------------------------+ |  +-------------------------+ |
|  each theme shows its AI category badge (Support, Setup,       |
|  Billing, Login, Checkout, Other)                              |
+--------------------------------------------------------------+
|  Recommendations                 [Download report]           |
|  1. Add a retry step to checkout — 31 mentions, negative      |
|  2. Publish refund timelines — 27 mentions, negative          |
+--------------------------------------------------------------+
|  Emerging trends                                             |
|  ! "checkout" up 40% this period                             |
+--------------------------------------------------------------+
```

- **States:**
  - **Empty** — "No feedback analysed yet. Choose a folder, then press Run analysis." with both controls visible and Run disabled until a CSV is found.
  - **Loading** — skeleton cards and panels inline; the run button shows progress.
  - **Error** — "The analysis could not be loaded." with Retry.
  - **Partial** — one side empty: "No themes met the threshold yet" while the other side renders; metrics that cannot be computed show "n/a", never zero.
- **Accessibility:** `h1` "Workspace dashboard"; header, nav, main landmarks; keyboard entry at the skip-to-content link, then the Run analysis button; metrics are text plus label, never colour-only; themes are `<ol>`; `aria-current="page"` on the Dashboard nav item.

## Screen 4 — Feedback (folder detail and public submissions)

```
+--------------------------------------------------------------+
| Feedback AI   [Dashboard] [Feedback] [Team]      [Account]   |
+--------------------------------------------------------------+
|  Feedback folder                                             |
|  Chosen folder: shopper-feedback (3 CSV files)               |
|    orders_q3.csv        1,204 rows   OK                      |
|    survey.csv             318 rows   OK                      |
|    broken.csv               —        ! 2 malformed rows      |
|                                     skipped, 18 imported     |
+--------------------------------------------------------------+
|  [ Run analysis ]        Status: Idle                        |
+--------------------------------------------------------------+
|  Recent submissions (public form)                            |
|  14:01  "Checkout took three tries"   sentiment: negative     |
+--------------------------------------------------------------+
```

- **States:** no folder chosen yet (controls visible, Run disabled), chosen folder with no CSV files ("That folder has no CSV files. Choose another."), running (per-file progress), complete (row counts, link to dashboard), analysis-service failure ("The analysis service did not respond." with Retry), per-file parse error.
- **Behaviour:** one press starts the run; while running the button is disabled; a second press does not start a second run.
- **Accessibility:** `h1` "Feedback"; header, nav, main landmarks; keyboard entry at the skip-to-content link; status region `aria-live="polite"`; `aria-current="page"` on the Feedback nav item.

## Screen 5 — Team (members and roles)

```
+--------------------------------------------------------------+
| Feedback AI   [Dashboard] [Feedback] [Team]      [Account]   |
+--------------------------------------------------------------+
|  Team members                                                |
|  +----------------------+-------------+------------------+   |
|  | Person               | Role        | Actions          |   |
|  | owner@acme.com       | Owner       | —                |   |
|  | sam@acme.com         | Admin       | [Change] [Remove]|   |
|  | ada@acme.com         | Member      | [Change] [Remove]|   |
|  +----------------------+-------------+------------------+   |
+--------------------------------------------------------------+
|  Invite a team member                                        |
|  Email  [____________________]   Role [Admin v]              |
|  [ Send invite ]                                             |
|  i Admins manage members and run analysis. Members read      |
|    dashboards, feedback and reports.                         |
+--------------------------------------------------------------+
```

- **States:** default, no members beyond the owner (explanation plus the invite form), invite validation error, already-a-member message (no duplicate row), invite sent confirmation, permission denied for a member (read-only view, invite form hidden with an explanation).
- **Accessibility:** `h1` "Team"; header, nav, main landmarks; keyboard entry at the skip-to-content link; the members table is a real `<table>` with `<th scope="col">`; the remove action opens a confirmation dialog with focus trapped and Escape to close; `aria-current="page"` on the Team nav item.

## Screen 6 — Public feedback form (no sign-in)

```
+--------------------------------------------------------------+
|  Acme Inc — Tell us how we did                               |
+--------------------------------------------------------------+
|  Your feedback                                               |
|  [___________________________________________________]       |
|  [___________________________________________________]       |
|  [ Send feedback ]                                           |
|  i Name and email are optional and are not sent to the       |
|    analysis service.                                         |
+--------------------------------------------------------------+
```

- **States:** default, validation error (empty message), submitting, success ("Thank you — your feedback was received."), rate-limited (message with retry timing).
- **Accessibility:** `h1` "Tell us how we did"; header and main landmarks; keyboard entry at the textarea; visible label on the textarea; success announced via `aria-live="polite"`. No authenticated navigation appears on this page.

## Screen 7 — Report

Not a separate screen: "Download report" on the dashboard produces a document with a fixed structure, and the download starts from that action.

```
Report: Acme Inc — feedback analysis
  Generated: 2026-11-28 14:02      Based on: analysis run at 14:02
  1. Summary            (workspace, record count, period)
  2. Satisfaction       (CSAT 72% sentiment-derived, NPS +18
                         sentiment-derived, Sentiment 0.31)
  3. What customers loved   (top-good themes, counts, categories)
  4. What customers complained about (top-bad themes, counts)
  5. Recommendations    (each with the theme it addresses)
  6. Emerging trends    (themes whose frequency changed)
```

- **States:** preparing (action disabled with progress), ready (download begins), error ("The report could not be generated." with Retry).
- **Behaviour:** the report reflects the last completed analysis; the run time it is based on is printed at the top; every satisfaction figure is labelled sentiment-derived inside the report, not only on screen (constraint C-12).
- **Accessibility:** the download control is a labelled button; the report itself uses heading levels in order and a real table for counts.

## Global shell

- Top navigation with three items (Dashboard, Feedback, Team) plus the account menu; the current page is marked with `aria-current="page"` and a non-colour cue (weight and underline), not colour alone.
- Mobile: navigation collapses to a menu button; dashboard panels stack top-good, then top-bad, then recommendations, then trends.
- Focus: a skip-to-content link is the first focusable element on every authenticated screen; focus rings are visible at 3:1.
- Contrast: text at 4.5:1 or better.
- Tenant isolation is a data rule, not a screen rule, but every screen shows only the active workspace's data (C-07); the workspace name is always visible in the header.
