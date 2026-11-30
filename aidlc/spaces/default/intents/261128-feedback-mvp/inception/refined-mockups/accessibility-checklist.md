# Accessibility Checklist — WCAG 2.1 AA

**Stage:** Refined Mockups · **Date:** 2026-11-28
**Standard:** WCAG 2.1 Level AA, as required by NFR5 in `inception/requirements-analysis/requirements.md`, using `.aidlc/knowledge/aidlc-design-agent/accessibility-wcag.md`.

## Perceivable

| Check | Requirement | Where it applies | How it is met |
|---|---|---|---|
| 1.1.1 | Non-text content has a text alternative | icons, trend arrows, chips | every icon is decorative (`aria-hidden`) or paired with text |
| 1.3.1 | Info and relationships conveyed in structure | all screens | real `<table>`, `<ol>`, `<section aria-labelledby>`; no layout tables |
| 1.4.1 | Colour is not the only means | sentiment chips, file results, trends | each carries a word ("negative", "partial", "up 40%") |
| 1.4.3 | Contrast ≥ 4.5:1 text, ≥ 3:1 UI | both themes | every token pair named in `mockups.md` is measured with a contrast checker at Build and Test, and the measured ratios are recorded there; any pair that fails is changed rather than waived |
| 1.4.4 | Text resizes to 200% without loss | all screens | rem-based type scale, no fixed-height text containers |
| 1.4.11 | Non-text contrast ≥ 3:1 | focus rings, borders, chart marks | accent ring at 3:1 on both surfaces |

## Operable

| Check | Requirement | Where it applies | How it is met |
|---|---|---|---|
| 2.1.1 | All functionality by keyboard | every screen | native controls; no div-buttons |
| 2.1.2 | No keyboard trap | modal, menus | focus trap only inside the delete dialog, Escape releases |
| 2.4.1 | Skip to content | authenticated shell | skip link is the first focusable element |
| 2.4.3 | Logical focus order | forms, tables | DOM order follows visual order |
| 2.4.6 | Headings and labels describe purpose | all screens | one `h1` per screen; panel headings `h2` |
| 2.4.7 | Visible focus | every interactive element | 3px ring, never `outline: none` |
| 2.5.5 | Target size ≥ 44×44 | mobile | all controls 44px minimum height |

## Understandable

| Check | Requirement | Where it applies | How it is met |
|---|---|---|---|
| 3.1.1 | Page language declared | all pages | `lang="en"` on `<html>` |
| 3.2.3 | Consistent navigation | authenticated shell | same three items in the same order |
| 3.3.1 | Errors identified in text | forms | field-level message naming the field and the fix |
| 3.3.3 | Error suggestion | forms | "That folder has no CSV files. Choose another." rather than a code |
| 3.3.4 | Reversible or confirmed important actions | workspace delete | confirmation naming what is removed |

## Robust

| Check | Requirement | Where it applies | How it is met |
|---|---|---|---|
| 4.1.2 | Name, role, value for controls | all interactive elements | native semantics first; ARIA only where needed (`role="switch"`, `aria-live`) |
| 4.1.3 | Status messages announced | run status, success, errors | `aria-live="polite"` regions |

## Theme-specific checks

- **Dark theme contrast** is verified independently for every token pair; inverting the light palette is not accepted as evidence.
- **`prefers-reduced-motion`** disables skeleton pulse and any transition longer than opacity.
- **`prefers-color-scheme`** is not used to choose the theme; the confirmed default is light, and a stored choice overrides it.

## Verification plan

1. Automated scan (axe or Lighthouse) on every screen in both themes.
2. Keyboard-only pass: unplug the mouse and complete the walkthrough.
3. Screen-reader pass over the dashboard, the public form and one error state.
4. Zoom to 200% and 400% at 320px and 1440px.
5. Colour-blindness simulation on the sentiment chips and trend arrows.

A screen is not done until checks 1 and 2 pass; 3–5 are recorded as evidence at Build and Test.
