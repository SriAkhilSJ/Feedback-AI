# Architecture Decisions — Domain Design

**Stage:** Domain Design · **Date:** 2026-11-28

## ADR-001: Follow the existing module boundaries

**Context:** The codebase already separates authentication, ingestion, text analysis, issue detection, recommendations, trends and reporting. v1 must extend that code, and the deadline is today. Two alternatives were viable: four coarse domain components, or a feature-sliced decomposition mirroring the screens.

**Decision:** Keep the existing module boundaries as the domain components, minus the modules v1 drops (chatbot, URL crawler, webhook intake).

**Consequences:**
- Positive: no reorganisation cost; the scan's component inventory already documents each boundary; the team's mental model is unchanged.
- Negative: FeedbackIntake still composes TextAnalysis, so ingestion and analysis change together more often than ideal.
- Neutral: the boundary can be tightened later without a rewrite, because the call is a single dependency edge.

**Alternatives Rejected:**
- Four coarse components (Identity & Access, Feedback Intake, Analysis & Insight, Reporting & Export): fewer parts, but every page change would touch one large concern and the existing code would be reorganised for no product gain.
- Feature-sliced components per screen: maps to the UI, but duplicates the analysis path between the dashboard and the report.

## ADR-002: Persistence is a dependency, not a component

**Context:** The scan found an in-memory store holding datasets, records, issues and recommendations as module-level lists, seeded at import, read by four endpoints alongside Supabase. Two sources of truth caused the consistency problems the quality assessment records.

**Decision:** PostgreSQL is the store of record and appears as an external dependency of the components that use it. No component owns an in-memory store. The demo seeding is removed in v1.

**Consequences:**
- Positive: one source of truth; restarts stop losing data; tenant scoping becomes enforceable in one place.
- Negative: local development now needs a reachable database, and the first tests need a fixture strategy.
- Neutral: the read paths that used the lists must be rewritten against the database, which is work the walkthrough needs anyway.

**Alternatives Rejected:**
- Keep the lists as a cache in front of Postgres: a cache without a TTL or invalidation is a second source of truth, which is the defect being fixed.
- Keep the lists for demo data only: the demo path and the real path would diverge, and trend comparison would read the wrong one.

## ADR-003: Masking lives inside TextAnalysis

**Context:** Feedback text leaves the system only through the model call. Masking was specified as a rule covering emails, phone numbers, @handles, runs of seven or more digits, and a detected customer name. The requirement fails if any path can reach the provider without it.

**Decision:** Masking is a step inside TextAnalysis, immediately before the provider call, and TextAnalysis is the only component with a provider dependency.

**Consequences:**
- Positive: there is exactly one egress path, so the rule cannot be bypassed by a new caller.
- Negative: TextAnalysis becomes the place to change when the mask list changes, and it now needs its own test coverage for the rule.
- Neutral: the public form and the CSV path share the same masking code, which is what FR4.1 requires.

**Alternatives Rejected:**
- Masking in FeedbackIntake: the public form and the CSV importer would each need to remember, and a future caller could skip it.
- Masking at the client: the server would then trust the client for a privacy guarantee.

## ADR-004: No separate dashboard component

**Context:** The dashboard shows two ranked theme panels, three satisfaction figures, recommendations and trends. A `DashboardQuery` component was considered to compose those reads.

**Decision:** The dashboard is a read projection composed in WebClient from IssueTracking, RecommendationEngine and TrendAnalysis. No component owns "the dashboard".

**Consequences:**
- Positive: ranking and trend logic stay in one place each, so the PDF report and the screen cannot disagree.
- Negative: WebClient makes several calls per screen load, which the 5-second p95 target must absorb.
- Neutral: if the read composition grows, a query component can be introduced later without changing ownership of the data.

**Alternatives Rejected:**
- A DashboardQuery component: it would be a pass-through that owns no entity, and it would duplicate the ranking rule the report also needs.
- Materialised view per screen: premature for 1,500 records and a same-day build.

## ADR-005: One reporting component, two distinct documents

**Context:** Two CSV files were at risk of being conflated: the report's data CSV and the per-record workspace export. They serve different purposes — a management summary and a raw data handover.

**Decision:** ReportingExport produces the PDF report, the report CSV (section, theme, category, mentions, sentiment, recommendation) and the per-record export (record id, date, text, sentiment, score, category, theme, source).

**Consequences:**
- Positive: one component owns role checks for both exports and keeps the two documents distinguishable.
- Negative: the component has two output shapes to test.
- Neutral: the report CSV and the records export may later diverge further without a boundary change.

**Alternatives Rejected:**
- Two components, one per format: duplicated the read model and the permission check.
- One CSV for both: the report would lose its summary rows or the export would lose record-level detail.
