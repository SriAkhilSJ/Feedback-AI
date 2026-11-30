# Team Allocation

**Stage:** Delivery Planning · **Date:** 2026-11-28
**Upstream:** `inception/units-generation/unit-of-work.md`, `inception/practices-discovery/team-practices.md`

A **mob** is the group that builds a Bolt; here the mob is one AI developer agent driven by the person, because team formation was skipped for this scope (`mvp`) and the repository has a single builder.

| Bolt | Units | Mob | Working agreement |
|---|---|---|---|
| 1 — Walking slice | U1 | `aidlc-developer-agent` (AI), navigated by the person | one story at a time; run the verification command before claiming done |
| 2 — Public form | U2 | `aidlc-developer-agent` (AI), navigated by the person | same |
| 3 — Team and data | U3 | `aidlc-developer-agent` (AI), navigated by the person | same |
| 4 — Reports | U4 | `aidlc-developer-agent` (AI), navigated by the person | same |
| 5 — Web client | U5 | `aidlc-developer-agent` (AI), navigated by the person | same |

## How this mob works

- **Serial.** One Bolt at a time, on `main`, per the team's trunk-based practice and the person's answer to Q3.
- **One driver.** The AI developer drives; the person navigates, runs the walkthrough, and judges readiness.
- **The gate is the review.** With one builder there is no second-person sign-off, so the pre-merge gate — the existing Oxlint check, the test suite and a production build — is the review substitute.
- **The walkthrough is the only priority order.** A step counts only once it runs on real data; a green build or a passing unit test is not the demonstration.

## Skill coverage and gaps

| Need | Covered by | Gap |
|---|---|---|
| FastAPI and Python | AI developer | none |
| React and Tailwind | AI developer | none |
| Postgres schema and RLS | AI developer | migrations are hand-applied in the Supabase SQL editor, so schema changes are a manual step before the code that needs them |
| Model provider integration | AI developer | the key and credit are unverified |
| Accessibility testing | AI developer | a screen-reader pass needs a person; recorded in the accessibility checklist |

No second mob is planned, so there is no hand-off contract between mobs; the contract between Units is in `contract-summary.md`.
