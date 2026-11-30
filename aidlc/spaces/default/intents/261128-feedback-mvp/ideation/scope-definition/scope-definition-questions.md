# Scope Definition — Questions

## Q1. [Product] Which order should the build follow?

The walkthrough fixes what must exist; this decides what is proven first when time is short.

- A. Dependency-first: workspace and data model, then ingestion, then analysis, then dashboard, then reports
- B. Risk-first: prove the app starts and the AI call returns, then build outward from there
- C. Value-first: the dashboard views you look at first, the plumbing behind them after
- D. Whatever reaches a working walkthrough fastest
- E. Not yet decided
- X. Other (please specify)

[Answer]: A. Dependency-first: workspace and data model, then ingestion, then analysis, then dashboard, then reports

## Q2. [Product] Which capabilities may ship thin in v1? (select all that apply)

"Thin" means the capability exists and works on real data, but is deliberately simple rather than complete.

- A. Emerging-trend analysis may be basic, with no forecasting
- B. Recommendations may be one line each rather than a ranked action plan
- C. Categories may come from a fixed list rather than being learned from the data
- D. Reports may be a single CSV export rather than a formatted document
- E. None — every capability must be complete in this version
- X. Other (please specify)

[Answer]: E. None — every capability must be complete in this version

## Q3. [Delivery] Is there a fixed time the walkthrough must run?

- A. Yes — working as early as possible today matters more than completeness
- B. No fixed hour; finish when the walkthrough passes
- C. Not yet known
- X. Other (please specify)

[Answer]: B. No fixed hour; finish when the walkthrough passes

## Consolidated Summary Confirmation

- The build follows a dependency-first order: workspace and data model, then ingestion, then AI analysis, then the dashboard, then reports.
- No capability may ship thin in v1: emerging-trend analysis, recommendations, categories and reports must all be complete rather than simplified.
- There is no fixed hour for the walkthrough; it is done when the walkthrough passes.

- Looks correct
- Request changes

[Answer]: Looks correct
