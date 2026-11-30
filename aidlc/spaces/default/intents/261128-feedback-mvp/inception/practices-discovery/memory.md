<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-11-28T17:44:04Z — read the scope document's "nothing later can be claimed until the step before runs on real data" as walking-skeleton discipline, because no artifact names the practice directly
- 2026-11-28T17:44:04Z — treated the constraint register's human-stated rules (C-01, C-03, C-06, C-07, C-14) as requirements owned by requirements-analysis, not as team rules, so the same constraint has one home

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-11-28T17:44:04Z — no spoke review ran: the collaborators switch is off for this scope, so the lead draft stands as the practices and the interview resolves them
- 2026-11-28T17:44:04Z — the org default is "deploy on merge to staging, then gated production"; the repository deploys production on push to `main` with no staging tier, so the practice records the observed topology and moves the gate before the merge instead of inventing a staging tier

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-11-28T17:44:04Z — chose `test-after` from evidence (no runner, no fixture, import-time side effects) rather than asserting the better-sounding practice; the person's answer at the interview overrides it
- 2026-11-28T17:44:04Z — applied the 80% coverage floor as delta coverage against a 0% baseline, because a whole-repository floor would be unreachable and an unreachable floor gets bypassed; called out in evidence.md as a narrowing that needs confirmation

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-11-28T17:44:04Z — does the person want a staging tier at all, given `main` deploys production today and the deadline is today?
- 2026-11-28T17:44:04Z — adopt Black/Prettier/Ruff in this intent (costs a formatting-only commit across ~5,800 lines) or hold the conventions by discipline for v1?
- 2026-11-28T17:44:04Z — should the standing security constraints also be recorded as team rules in `discovered-rules.md`, or left solely in the constraint register?
