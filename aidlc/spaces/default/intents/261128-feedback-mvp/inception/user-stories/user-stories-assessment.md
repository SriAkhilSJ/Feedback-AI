# User Stories Assessment

**Stage:** User Stories · **Date:** 2026-11-28

## Decision

**Execute** — user stories are needed for this intent.

## Rationale

The product has four distinct user roles with materially different goals (owner, analyst, feedback author, operator), a user-facing walkthrough across two hosts, and business logic — ranking, thresholds, masking, duplicate detection — whose correctness can only be expressed as observable acceptance criteria. Requirements alone state what the system must do; they do not say who does it or what a person sees when it fails.

## Factors considered

- **Project type:** brownfield, with three implemented surfaces and an untested baseline.
- **User-facing scope:** six Must capabilities spanning three screens and a public form.
- **Complexity signals:** ranking rules, a frequency threshold, sentiment-derived metrics, tenant isolation, and a provider call that can fail.
- **Team shape:** a single builder, so stories double as the Bolt-sized work units.

## Where stories add the most value

1. **Ingestion honesty** — a partial run must be distinguishable from a clean one; that only becomes testable when written as a person's expectation.
2. **The public form's boundary** — the single unauthenticated write, its workspace binding and its rate limit.
3. **Metric labelling** — CSAT and NPS are proxies; the acceptance criteria are what stop them being presented as surveyed data.
4. **Operator evidence** — a health check that proves a query, and tenant isolation that can be demonstrated rather than asserted.

## Alternative coverage considered

Not chosen: requirements-only. The requirements fix pass/fail for the system, but they do not fix who acts, what they see on failure, or the order in which a person meets the product — which is what Delivery Planning and Code Generation need.
