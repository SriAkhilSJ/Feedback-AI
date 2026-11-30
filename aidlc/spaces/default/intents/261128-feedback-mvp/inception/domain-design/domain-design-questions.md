# Domain Design — Questions

## Q1. [Architect] How coarse should the components be?

The existing code already has module boundaries the scan documented. This choice decides whether the domain model follows them, merges them, or splits them.

- A. Follow the existing module boundaries — keep the modules the scan found, minus the ones v1 drops (chatbot, crawler, webhook)
- B. Four coarse domain components — Identity & Access, Feedback Intake, Analysis & Insight, Reporting & Export
- C. Feature-sliced — one component per capability group (auth, ingestion, public form, analysis, dashboard, reports, data controls)
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. Follow the existing module boundaries — keep the modules the scan found, minus the ones v1 drops (chatbot, crawler, webhook)

## Consolidated Summary Confirmation

- Eight components follow the module boundaries the scan found: WebClient, IdentityAccess, FeedbackIntake, TextAnalysis, IssueTracking, RecommendationEngine, TrendAnalysis, ReportingExport.
- The chatbot, URL crawler and webhook modules are dropped, as v1-feature-relevance records.
- PostgreSQL and the model API are dependencies of components, not components; no in-memory store survives.
- Every entity has exactly one owning component, and the dependency graph is acyclic.

- Looks correct
- Request changes

[Answer]: Looks correct
