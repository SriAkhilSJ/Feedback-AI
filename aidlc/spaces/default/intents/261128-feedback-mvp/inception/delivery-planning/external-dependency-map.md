# External Dependency Map

**Stage:** Delivery Planning · **Date:** 2026-11-28
**Upstream:** `ideation/feasibility/raid-log.md`, `ideation/feasibility/constraint-register.md`, `inception/delivery-planning/bolt-plan.md`

A **Bolt** is one build pass over a piece of the work. This file lists what outside the team could hold a Bolt up. The person answered Q4 as "nothing known", so each row is recorded by the feasibility stage's evidence, with the owner and what happens if it slips.

| Dependency | Owner | Lead time | Blocks | If it slips |
|---|---|---|---|---|
| OpenAI-compatible API key with credit | Person | minutes | Bolt 1 (analysis step) | the slice cannot reach a populated dashboard; every later Bolt stalls behind it |
| Reachable Supabase Postgres with the schema applied | Person | minutes to an hour (the schema is applied by hand) | Bolt 1 (first write) | no store of record; nothing can be verified on real data |
| A real folder of CSV feedback | Person | minutes | Bolt 1 (the run) | verification runs on synthetic data only, which the walkthrough does not accept |
| Hosting accounts (Render, Vercel) | Person | none today | Bolt 5's release, not the walkthrough | the build still verifies locally; the deploy waits |

## Not a dependency

- **No external team hand-off.** There is one builder and one system.
- **No approval lead time.** The person is the approver and the builder.
- **No data-availability window.** The CSVs are already exportable.

## Watch item

The feasibility stage recorded all four as unverified rather than confirmed. The person's "nothing known" is not the same as "checked": each is a two-minute check at the start of Bolt 1, and the plan treats them as the first thing to confirm, not as assumptions to build on.
