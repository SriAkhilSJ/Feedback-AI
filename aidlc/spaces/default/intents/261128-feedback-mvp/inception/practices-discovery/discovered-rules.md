# Discovered Rules

Hard constraints the person stated in the practices-discovery interview. A rule
belongs here only when they said it, in substance, as a constraint on how we work;
anything inferred from the code or from a framework default belongs in
`team-practices.md` and does not appear here.

Three things are deliberately **not** in this file:

- The product and security constraints the person stated earlier — workspace
  isolation on every read and write, personal data masked before text leaves the
  system, provider key never in the browser, the fixed delivery stack — already live
  in `ideation/feasibility/constraint-register.md` as C-01, C-03, C-06, C-07 and C-14.
  They are requirements for the requirements-analysis stage, and restating them here
  would give the same constraint two homes.
- The mixed testing methodology and the walking-skeleton-first sequencing. The person
  stated both, and both are how we work rather than permanent prohibitions, so they
  are recorded in `team-practices.md` under `## Testing Posture` and
  `## Walking Skeleton`.
- The deferral of formatters and linters until after v1. That is a decision scoped to
  this intent and expires by design, so it is recorded as a deferred decision in
  `team-practices.md` under `## Code Style`, not as a standing team rule.

## Mandated

- ALWAYS keep whole-repository line coverage at or above 80% before merging to `main` — backend and frontend, existing code as well as new, measured over the repository rather than as delta coverage against the Construction baseline. The person affirmed the whole-repository reading explicitly. (stated 2026-11-28)
- ALWAYS treat a merge to `main` as the production release, and a revert of the commit as the rollback path. (stated 2026-11-28)

## Forbidden

- NEVER add a staging tier or a manual approval step between merge and production in this intent — the person chose straight-to-production on merge to `main`, with a commit revert as the only rollback. (stated 2026-11-28)
