# Interaction Specification

**Stage:** Refined Mockups · **Date:** 2026-11-28
**Upstream:** `ideation/rough-mockups/user-flow.md`, `inception/user-stories/stories.md`, `inception/requirements-analysis/requirements.md`

Component specs follow `.aidlc/knowledge/aidlc-design-agent/component-spec-template.md`.

## Run analysis button

| Field | Value |
|---|---|
| Component | RunAnalysisButton |
| Description | Starts one analysis run over the chosen folder |
| Category | action |

### States
| State | Description | Trigger |
|---|---|---|
| default | Enabled, accent fill, label "Run analysis" | folder has ≥1 CSV |
| disabled | 50% opacity, label at full ink, not focusable, no border-contrast claim | no folder, empty folder, all files failed, or member role |
| loading | Spinner in the button, label "Analysing…", disabled | run in progress |
| success | Returns to default, status text reads "Done · N files processed" | run finished |
| error | Returns to default, inline error below the bar with Retry | service failure |
| hidden | Not rendered | signed-in member |

### Props
| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| `fileCount` | number | yes | 0 | Controls disabled state |
| `canRun` | boolean | yes | false | False for member role |
| `onRun` | function | yes | — | Starts the run |

### Responsive behaviour
| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Full width under the folder summary |
| tablet (768–1024px) | Inline with the summary |
| desktop (>1024px) | Inline, right of the folder summary |

### Accessibility
| Requirement | Implementation |
|---|---|
| ARIA role | native `<button>` |
| Keyboard interaction | Tab to focus, Enter/Space to activate |
| Label | visible text "Run analysis"; `aria-disabled` mirrors `disabled` |
| Contrast ratio | accent fill with white label meets 4.5:1 in both themes; disabled controls make no contrast claim |
| Screen reader | announces "Run analysis, button" then the status text via `aria-live="polite"` |
| Focus management | focus stays on the button after a run; moves to the error Retry on failure |
| Contrast ratio | accent fill against white text meets 4.5:1 for the label; verified with a contrast checker at build time |

---

## Theme toggle

| Field | Value |
|---|---|
| Component | ThemeToggle |
| Description | Switches light/dark, persists the choice |
| Category | input |

### States
| State | Description | Trigger |
|---|---|---|
| light | Sun icon + "Light" | default, and first visit |
| dark | Moon icon + "Dark" | user choice |
| stored | The stored choice, restored on next visit | returning user |

### Accessibility
| Requirement | Implementation |
|---|---|
| ARIA role | `role="switch"` with `aria-checked` |
| Keyboard interaction | Tab to focus, Space to toggle |
| Label | `aria-label="Dark theme"` |
| Screen reader | state announced as on/off |
| Focus management | stays on the switch |

### Props
| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| `theme` | `"light" \| "dark"` | yes | `"light"` | active theme |
| `onChange` | function | yes | — | persists the choice under `theme` in local storage |

### Responsive behaviour
| Breakpoint | Behaviour |
|---|---|
| mobile | inside the account menu, full-width row |
| desktop | inside the account menu, same row as Sign out |

### States (interaction)
| State | Behaviour |
|---|---|
| hover | subtle background on the row |
| focus | 3px accent ring, offset 2px |

---

## Metric card

| Field | Value |
|---|---|
| Component | MetricCard |
| Description | One satisfaction measure with its definition |
| Category | display |

### States
| State | Description | Trigger |
|---|---|---|
| loading | Skeleton bar the width of the figure | run in progress |
| populated | Figure, label, "sentiment-derived" note | data present |
| unavailable | "n/a" with a reason line | cannot be computed |

### Accessibility
| Requirement | Implementation |
|---|---|
| ARIA role | `<section aria-labelledby>` |
| Screen reader | "CSAT, 72%, sentiment-derived" read as one phrase |
| Contrast ratio | figure in ink, note in muted at 4.5:1 or better |

### Props
| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| `label` | string | yes | — | metric name (CSAT, NPS, Sentiment score) |
| `value` | string | yes | — | formatted figure, or `"n/a"` |
| `note` | string | yes | `"sentiment-derived"` | the definition line |
| `state` | `"loading" \| "populated" \| "unavailable"` | yes | `"populated"` | selects the rendering |

### Responsive behaviour
| Breakpoint | Behaviour |
|---|---|
| mobile | one card per row |
| tablet | three across if space allows, else two plus one |
| desktop | three equal columns |

---

## Theme panel (loved / complained)

| Field | Value |
|---|---|
| Component | ThemePanel |
| Description | Ranked themes with category and mention count |
| Category | display |

### States
| State | Description | Trigger |
|---|---|---|
| loading | Three skeleton rows | run in progress |
| populated | Ordered list of rows | themes above threshold |
| empty | "No themes met the threshold yet." | threshold not reached |
| partial | One side empty, other rendered | asymmetric result |

### Accessibility
| Requirement | Implementation |
|---|---|
| ARIA role | `<section aria-labelledby>` containing an `<ol>` |
| Screen reader | list announces "3 items"; each row reads rank, theme, category, mentions |
| Contrast ratio | category badge text ≥ 4.5:1 on its tint |

### Props
| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| `tone` | `"loved" \| "complained"` | yes | — | sets the panel heading and dot |
| `themes` | array of `{rank, name, category, mentions}` | yes | `[]` | rows in rank order |
| `state` | `"loading" \| "populated" \| "empty" \| "partial"` | yes | `"populated"` | selects the rendering |

### Responsive behaviour
| Breakpoint | Behaviour |
|---|---|
| mobile | full width, stacked; rows keep rank and count |
| tablet | full width |
| desktop | half width, side by side with the other panel |

---

## Public submission form

| Field | Value |
|---|---|
| Component | PublicFeedbackForm |
| Description | Unauthenticated submission into one workspace |
| Category | input |

### States
| State | Description | Trigger |
|---|---|---|
| default | Textarea + button + privacy line | page load |
| invalid | Field error under the textarea, text preserved | empty submit |
| submitting | Button disabled with spinner | submit |
| success | Inline confirmation, form cleared | accepted |
| rate-limited | Error with retry time, text preserved | HTTP 429 |

### Accessibility
| Requirement | Implementation |
|---|---|
| ARIA role | native `<form>`, labelled `<textarea>` and inputs |
| Keyboard interaction | Tab order: message → name → email → button |
| Label | visible label "Your feedback" |
| Screen reader | success announced via `aria-live="polite"` |
| Contrast ratio | 4.5:1 text, 3:1 button |

### Fields
| Field | Label | Required | Autocomplete |
|---|---|---|---|
| message | "Your feedback" | yes | off |
| name | "Your name (optional)" | no | `name` |
| email | "Email (optional)" | no | `email` |

Order top to bottom: message, name, email, button.

### Props
| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| `workspaceId` | string | yes | — | from the page URL; binds the submission |
| `onSubmit` | function | yes | — | posts the three fields |

### Responsive behaviour
| Breakpoint | Behaviour |
|---|---|
| mobile | full width, 16px side padding, controls 44px tall |
| desktop | 640px centred column |

---

## Remaining components

Each is specified the same way as the four above: states, props, responsive behaviour, accessibility.

| Component | States | Props | Responsive | Accessibility |
|---|---|---|---|---|
| **PublicFeedbackForm** | default, invalid, submitting, success, rate-limited | `workspaceId` (string, required), `onSubmit` (function) | single column < 768px; 640px max width above | `<form>` + labelled `<textarea>` and inputs; success via `aria-live`; Tab: message → name → email → button |
| **DataTable** | loading, populated, empty, partial | `columns`, `rows`, `caption` | becomes stacked rows < 768px with each cell labelled | native `<table>`, `<caption>`, `<th scope="col">`; row count announced |
| **Modal** (delete confirmation) | closed, open, confirming, error | `title`, `onConfirm`, `onCancel`, `destructive` | full-screen sheet < 768px; centred card above | `role="dialog"` + `aria-modal`, focus trapped, Escape closes, focus returns to trigger |
| **CategoryBadge** | default | `category` (one of the fixed nine + Other) | unchanged | text-only semantics; tint chosen so text meets 4.5:1 |
| **TrendRow** | up, down, unchanged | `theme`, `delta`, `direction` | wraps below 480px | arrow is `aria-hidden`; direction stated in text ("up 40%") |
| **InlineAlert** | info, warning, error, success | `tone`, `message`, `action` | full width | `role="status"` for info/success, `role="alert"` for error |
| **Skeleton** | animating, static | `width`, `height` | fills container | `aria-hidden`; reduced motion renders a static bar |

## Interaction rules across screens

1. **One primary action per screen section.** The accent fill appears once per section; everything else is secondary.
2. **Destructive actions confirm.** Workspace deletion opens a dialog naming what is removed, focus trapped, Escape to close, focus returned to the trigger.
3. **No silent failures.** Every failed request renders inline with an action, and a failed analysis never shows substitute data.
4. **State is never colour-only.** Sentiment chips, trend arrows and file results all carry text or an icon.
5. **Focus is never lost.** After any async action, focus stays on the trigger or moves to the error remedy.
6. **The theme change is instant.** No page reload; the toggle writes the choice and updates tokens only.
