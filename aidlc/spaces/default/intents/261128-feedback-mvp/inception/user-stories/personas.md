# Personas — Feedback AI MVP

**Stage:** User Stories · **Date:** 2026-11-28
**Sources:** `inception/requirements-analysis/requirements.md`, `aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/business-overview.md`, `inception/practices-discovery/team-practices.md`

## P1 — Priya, the workspace owner

- **Role:** Runs the business that bought the product; sets it up, invites the team, decides whether it is ready.
- **Goals:** Stop reading feedback by hand; see what customers love and hate in one place; prove the product works today.
- **Pain points:** Feedback arrives as CSV exports nobody opens; the existing tool has never been verified end to end; there is no time for polish.
- **Context:** Signs in on a laptop, does the first run herself, judges the result by walking through it.
- **Priority:** Highest — every Must capability serves her.

## P2 — Arjun, the analyst

- **Role:** Staff member who reads the analysis daily inside one workspace.
- **Goals:** Know which complaints matter most and what to do about them; get a report into a management meeting.
- **Pain points:** Ranked lists that do not say why; reports that take an hour to assemble; dashboards that fail silently.
- **Context:** Reads, does not administer; needs the empty, loading and error states to be honest.
- **Priority:** High — the dashboard and reports exist for him.

## P3 — Dana, the feedback author

- **Role:** A customer of the business, submitting feedback through a public page.
- **Goals:** Say what happened in two sentences and be done.
- **Pain points:** Forms that demand an account; unclear privacy; being asked for the same thing twice.
- **Context:** Arrives from a link, on a phone as often as a desktop, submits once.
- **Priority:** High — the public form is one of the six Must capabilities.

## P4 — Sam, the platform operator

- **Role:** The person who deploys, verifies and rolls back. In this project, the same person as Priya.
- **Goals:** Know a deploy worked; keep tenants apart; keep failures visible.
- **Pain points:** A health check that lies; a cold start mistaken for a bug; no test suite to trust.
- **Context:** Pushes to `main`, waits for two hosts, runs the walkthrough.
- **Priority:** High — the non-functional requirements rest on this role.

## Relationships and ranking

P1 owns the workspace and grants P2 access; P3 writes into P1's workspace without an account; P4 operates the system all three depend on. When priorities conflict, P1's walkthrough wins, because readiness is judged there.
