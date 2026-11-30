# Project-Level Rules

> Project-specific specialisation and corrections. Loaded after `org.md` and
> `team.md` as strict-additive guidance.
> Populated by practices-discovery and the self-learning loop.
>
> Use sparingly: most teams don't need a project layer. Reach for it
> only when this specific project needs stable, durable guidance beyond the
> team practice (for example, package-specific release checks or an additional
> regression suite for a legacy component).

## Way of Working

<!-- Project-specific specialisation. Example: -->
<!-- This monorepo requires package-scoped branch names and a package owner -->
<!-- review in addition to the team's normal merge policy. -->
<!-- A project that merges into another branch than team.md names says so on its own line, read before team.md's: -->
<!-- - **Integration branch**: develop -->

## Walking Skeleton

<!-- Project-specific specialisation. Example: -->
<!-- The walking skeleton must exercise the legacy service adapter as well -->
<!-- as the new service boundary. -->

## Testing Posture

<!-- Project-specific specialisation. -->

## Guard Policy

<!-- Project-specific. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

<!-- Project-specific specialisation. -->

## Code Style

<!-- Project-specific specialisation. -->

## Tech Stack

<!-- Technology choices locked for this project. -->

## Decided

<!-- Decisions made in earlier stages that should not be re-asked. -->
<!-- Format: DECIDED: [decision] (Stage [slug], [date]) -->

## Scope Overrides

<!-- Custom scope rules for this project. -->

## Forbidden

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: - NEVER [behavior] (affirmed [date]) -->
<!-- Example: - NEVER throw exceptions across service layer boundaries (affirmed 2026-05-17) -->

- NEVER add a staging tier or a manual approval step between merge and production in this intent — the person chose straight-to-production on merge to `main`, with a commit revert as the only rollback. (stated 2026-11-28) (affirmed 2026-11-28)

## Mandated

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: - ALWAYS [behavior] (affirmed [date]) -->
<!-- Example: - ALWAYS use Result<T,E> for fallible operations in service layer (affirmed 2026-05-17) -->

- ALWAYS keep whole-repository line coverage at or above 80% before merging to `main` — backend and frontend, existing code as well as new, measured over the repository rather than as delta coverage against the Construction baseline. The person affirmed the whole-repository reading explicitly. (stated 2026-11-28) (affirmed 2026-11-28)

- ALWAYS treat a merge to `main` as the production release, and a revert of the commit as the rollback path. (stated 2026-11-28) (affirmed 2026-11-28)

- ALWAYS exercise the running product in a browser before claiming a unit, a stage or the MVP is done — and treat a skipped browser leg as NOT RUN, never as a pass. The 2026-11-29/30 run closed 20 of 20 stages with every document gate green while the product still advertised webhooks and a chatbot it never built, read a token nothing wrote, left the dashboard on "Analysing…" for ever after a stale run id, saved no report file while saying it had, and let the sidebar cover the page at 320 px. None of that is visible to a review that compares code to documents; all of it is visible to six browser tests. (learned 2026-11-30) <!-- cid:261128-feedback-mvp:ci-pipeline:b42ddc8333f6ebe2ae2295f7cacd7583adb842d3357785551447f3e1d5664c79 -->

## Corrections

<!-- Project-specific corrections from human feedback. -->
<!-- Format: NEVER/ALWAYS [behavior] (learned [date]) -->
