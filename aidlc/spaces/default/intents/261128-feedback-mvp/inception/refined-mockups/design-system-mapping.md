# Design System Mapping

**Stage:** Refined Mockups · **Date:** 2026-11-28
**Upstream:** `ideation/rough-mockups/wireframes.md`, `inception/requirements-analysis/requirements.md`, `inception/practices-discovery/team-practices.md` (`## Code Style`)

## Existing system to build on

The repository already ships a Tailwind 3 configuration with a `brand` and `navy` palette and `glass`, `premium` and `glow` shadows (`frontend/tailwind.config.js`). The refinement keeps the palette as the source of colour and **retires the decorative shadows**: `glass`, `premium` and `glow` are not used on authenticated screens, because the direction is simple and professional.

## Token mapping

| Design token | Tailwind source | Notes |
|---|---|---|
| `--surface` | `bg-white` / `bg-gray-900` | card background per theme |
| `--canvas` | `bg-gray-50` / `bg-gray-950` | page background |
| `--ink` | `text-gray-900` / `text-gray-100` | primary text |
| `--muted` | `text-gray-500` / `text-gray-400` | secondary text, 4.5:1 verified |
| `--line` | `border-gray-200` / `border-gray-800` | dividers, card borders |
| `--accent` | `brand` palette | one primary action per section |
| `--positive` | `emerald-600` / `emerald-400` | loved themes, positive sentiment |
| `--negative` | `red-600` / `red-400` | complaints, negative sentiment |
| `--warning` | `amber-700` / `amber-400` | partial runs, rate limits |

## Component inventory

| Component | Built from | Used on |
|---|---|---|
| `Card` | `rounded-xl border bg-surface shadow-sm` | all screens |
| `Button` (primary/secondary/danger) | native `<button>` + tokens | all screens |
| `MetricCard` | `Card` + figure + note | S3 |
| `ThemePanel` | `Card` + `<ol>` rows + `CategoryBadge` | S3 |
| `CategoryBadge` | tinted pill, text ≥ 4.5:1 | S3, S7 |
| `TrendRow` | arrow icon + text label + percentage | S3 |
| `RunBar` | `Card` + folder summary + `Button` + status | S3, S4 |
| `DataTable` | native `<table>` with `<th scope>` | S4, S5 |
| `Skeleton` | animated bar, disabled under reduced motion | S3, S4 |
| `InlineAlert` | icon + text + optional action | S3, S4, S6 |
| `Modal` | `role="dialog"`, focus trap, Escape | S5 delete confirmation |
| `ThemeToggle` | `role="switch"` | account menu |
| `PublicFeedbackForm` | `<form>` with message, name, email | S6 |
| `ExportButton` | secondary button, hidden for member | S5 |
| `DeleteWorkspaceDialog` | `Modal` + destructive confirm, owner only | S5 |

## What is deliberately not adopted

- The `Canvas3D` hero and the `three` / `@react-three/fiber` dependencies — not used on any MVP screen.
- The marketing landing page treatment.
- Any second CSS framework or CSS-in-JS: Tailwind utilities only, per the team's `## Code Style`.
- `glass`, `premium`, `glow` shadows on authenticated surfaces.

## Naming and structure

Components are `PascalCase` files matching the component name, placed under `frontend/src/components/`, per the team's affirmed code style. Pages stay `PascalCase` under `frontend/src/pages/`. No TypeScript — the delivery stack is fixed at plain `.jsx`.
