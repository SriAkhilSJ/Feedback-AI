# Mockups — Refined

**Stage:** Refined Mockups · **Date:** 2026-11-28 · **Fidelity:** mid-to-high (layout, hierarchy, states, tokens — not pixel comps)
**Upstream:** `ideation/rough-mockups/wireframes.md`, `ideation/rough-mockups/user-flow.md`, `inception/user-stories/stories.md`, `inception/requirements-analysis/requirements.md`, `inception/practices-discovery/team-practices.md`

**Direction:** light and dark with a user toggle (light default), comfortable density, simple and professional — restrained colour, one accent, no decorative effect that does not convey state.

## Design tokens

| Token | Light | Dark |
|---|---|---|
| `--surface` | `#ffffff` | `#111827` |
| `--canvas` | `#f9fafb` | `#030712` |
| `--ink` | `#111827` | `#f3f4f6` |
| `--muted` | `#6b7280` | `#9ca3af` |
| `--line` | `#e5e7eb` | `#1f2937` |
| `--accent` | brand violet 600 | brand violet 700 |
| `--positive` | `#059669` | `#34d399` |
| `--negative` | `#dc2626` | `#f87171` |
| `--warning` | `#b45309` | `#fbbf24` |
| `--badge-positive-bg` | `#ecfdf5` | `#064e3b` |
| `--badge-negative-bg` | `#fef2f2` | `#7f1d1d` |
| `--badge-text-positive` | `#065f46` | `#a7f3d0` |
| `--badge-text-negative` | `#991b1b` | `#fecaca` |

- **Type scale:** 0.75 / 0.84 / 0.94 / 1.06 / 1.375 / 1.75 / 2.125 rem, one family (system UI stack), no display face.
- **Accent use:** brand violet 600 (light) and 700 (dark) carry white labels and are the only filled buttons; violet 400/300 appear only as text or icon accents on dark, never behind white text.
- **Badge tints:** the `--badge-*` tokens above are the only tints; a badge uses its tint background with its matching text token.
- **Spacing:** 4 / 8 / 12 / 16 / 24 / 32 / 48 px. Comfortable density means 16px card padding and 24px gutters.
- **Radius:** 10px controls, 14px cards. **Shadow:** one elevation only (`0 1px 2px` + `0 8px 24px` at 6%).
- **Motion:** 150–200ms ease-out; `prefers-reduced-motion` disables all but opacity.

## Screen set (7)

Each screen is a refinement of its wireframe and carries the story IDs it serves.

### S1 — Sign in / Sign up · US1.1
- Centred card, 400px wide, on the canvas. One accent button. Secondary link "Create a workspace".
- Fields with visible labels above, inline error below the field, `aria-describedby` wired.
- **States:** default, submitting (button spinner, disabled), error, success (redirect).
- **Density:** comfortable — 48px control height.

### S2 — Create workspace · US1.1, US1.2
- Single field plus the fixed Owner role. Explains invitations follow.
- **States:** default, validation error, submitting, success.

### S3 — Dashboard · US1.3, US1.5, US2.1–US2.3
- **Run bar** at the top: folder summary, `Choose folder`, `Run analysis` (disabled until a CSV is found, hidden for members), status text right-aligned.
- **Metric row:** three cards — CSAT, NPS, Sentiment score — each with the figure, a one-line definition and the label *sentiment-derived*.
- **Two equal panels:** What customers loved / What customers complained about — same heading level, same width, neither collapsed. Rows are `rank · theme · category badge · mentions`.
- **Recommendations panel:** ranked, each row naming the theme and the evidence. Its header carries the two download controls — `Download PDF` and `Download CSV` — visible to owner, admin and member.
- **Download states:** `preparing` (control disabled with progress), `ready` (download begins), `error` (inline message with Retry).
- **Trends panel:** theme, direction arrow plus a text label, percentage change.
- **States:** empty (no analysis), folder-ready, running (with a line saying a cold start can take about 30 seconds), populated, first-run (trends panel says no previous run to compare), partial (one panel empty), error (service failed, with Retry).
- **Theme toggle** lives in the account menu, not in the primary navigation.
- The header always shows the workspace name, so it is clear whose data is on screen.

### S4 — Feedback · US1.3, US1.4, US3.1
- Folder detail table: file name, size, result (`OK`, `partial · n skipped · m duplicates`, `failed`). Malformed rows and duplicate skips are counted separately, so a partial run is never presented as complete.
- Secondary `Choose folder` / `Run analysis` pair, identical behaviour to the dashboard.
- Recent submissions list: time, message, sentiment chip. A submission that arrived after the last run shows `sentiment: not analysed yet`; zero submissions shows "No submissions yet — share the public link."
- **States:** no folder, empty folder, all-files-failed, running, complete, partial, no usable records (every row malformed — a distinct message, dashboard unchanged), service failure.

### S5 — Team and workspace data · US1.2, US1.6
- Members table: person, role, actions.
  - **Change role** — a select on the row (admin ↔ member); the owner row has no actions and no role change is offered on it.
  - **Remove** — opens the confirmation dialog naming the person; on confirm the row disappears; on failure an inline message and the row stays.
  - Error states: role change refused (last admin), remove refused (owner), network failure with Retry.
- Invite form: email plus role select. Absent for members, present for owner and admin.
- **Workspace data section**, below the members table:
  - `Export records (CSV)` — visible to owner and admin; hidden for member. Columns: record id, submitted date, feedback text, sentiment, sentiment score, category, theme, source (csv or form). This is the per-record export and is labelled as distinct from the report's CSV.
  - `Delete workspace` — visible to owner only; hidden for admin and member, and the endpoint refuses an admin's direct call with a visible error (AC1.6.4). The confirmation names exactly what is removed: the workspace's feedback records, issues, recommendations and reports.
  - After a successful delete the person lands on the sign-in screen with the message "Workspace deleted."
- **States:** default, no members beyond the owner, validation error, already-a-member, invite sent, read-only (member), permission denied (admin calling delete).

### S6 — Public feedback form · US3.1–US3.3
- Single column, 640px max, workspace name as the page title.
- Fields: **message** (required textarea), **name** (optional), **email** (optional). One primary button.
- Privacy line under the button: name and email are optional and are never sent for analysis.
- **States:** default, validation error, submitting, success, rate-limited (HTTP 429 message with retry time).
- Tab order: message → name → email → button.

### S7 — Report · US2.4
- Not a screen: a document with six ordered sections — Summary, Satisfaction, Loved themes, Complaints, Recommendations, Trends.
- Every satisfaction figure carries *sentiment-derived* inside the document.
- Two downloads, launched from the recommendations panel header on S3:
  - **PDF report** — the six sections above.
  - **Report CSV** — the report's own data: one row per theme and per recommendation, with section, theme, category, mentions, sentiment and recommendation. It is not the per-record export.
- **States:** preparing, ready (download begins), error with Retry.

## Responsive behaviour

| Breakpoint | Behaviour |
|---|---|
| < 768px | Single column; navigation collapses to a menu; panels stack loved → complained → recommendations → trends; tables become stacked rows |
| 768–1023px | Two-column metric row; panels stay stacked; side navigation icon-only |
| ≥ 1024px | Full layout; panels side by side; max content width 1240px, never stretched |

## Global shell

- **Header:** workspace name on the left (the tenant cue), three navigation items (Dashboard, Feedback, Team) in the middle, account menu on the right. The current item is marked with `aria-current="page"`, weight and underline — never colour alone.
- **Account menu, in order:** workspace name, `Theme` toggle (light/dark), `Sign out`.
- **Skip link:** first focusable element on every authenticated page, visible on focus, jumps to the main region.
- **Mobile (< 768px):** the three items collapse into a menu button; the account menu stays reachable; the header stays sticky and keeps the workspace name visible.
- **Unauthenticated screens (S1, S2, S6):** no primary navigation; the workspace name appears only on the public form; the account menu is absent.

## Simple and professional — what that rules out

No 3D hero, no gradient meshes, no glassmorphism, no animated counters, no decorative illustration on authenticated screens. The only colour outside the palette is the accent, used for the single primary action per screen and for the focus ring.
