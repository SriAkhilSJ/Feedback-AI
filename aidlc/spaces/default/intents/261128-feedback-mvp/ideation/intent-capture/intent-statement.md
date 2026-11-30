# Intent Statement

## Problem Statement

A business's staff cannot read all of its incoming customer feedback by hand, so the feedback it already collects is not turned into understanding ([Q9]).

The MVP removes that manual reading: unstructured feedback arrives through a CSV upload and a public website form, and the platform produces sentiment, categories, ranked top complaints and top praise, improvement recommendations, and a downloadable report ([Q2]).

The product is the app already in the folder, extended rather than rebuilt: a Vite + React frontend on a FastAPI API and PostgreSQL database ([Q1]).

## Target Customer

- The business that owns a workspace: its staff upload the feedback and read the analysis ([Q9], [Q4]).
- An owner invites team members with admin and member roles into that isolated workspace ([Q4]).

## Success Metrics

- **Done, stated as one walkthrough**: sign up, create a workspace, upload a CSV, see sentiment, categories, top complaints and top praise, download a report; a visitor submits the public website form and the submission appears in the dashboard; the AI recommendations are shown and judged useful — with no errors along the way ([Q2]).
- **"Top" is defined**: themes are ranked by frequency and sentiment intensity together, and each view shows every theme above a frequency threshold, with no fixed count ([Q3], [Q11]).
- **Satisfaction is visible**: the dashboard shows three measures — CSAT, NPS and a sentiment-derived satisfaction score — with CSAT and NPS derived from the AI sentiment rather than from captured ratings, so they are the project's own variants of those metrics ([Q8], [Q10]).
- The work is due today: a submission or demo deadline ([Q12]).

## Initiative Trigger

- A submission or demo deadline: today ([Q12]).
- No external recipient: the person alone decides the MVP is ready, by running the walkthrough ([Q6]).

## Initial Scope Signal

- Workflow-selected scope: `mvp` ([scope]).
- Product boundary: no exclusions were named; the options the person declined are not exclusions either, and only what these answers state is in scope ([Q7]).
- The existing app is extended, not rebuilt; the Next.js / TypeScript / Tailwind list is aspirational ([Q1]).
- Authentication is standard: one business per account, an isolated workspace, and an owner inviting admin and member roles ([Q4]).
- Feedback reaches an external LLM API only after personal data is masked or stripped ([Q5]).

## Assumptions & Open Questions

- [assumption] The feedback analysed is the business's own customers' feedback; no separate end-customer audience is modelled.
- [assumption] The trigger is a deadline the person is working to; no external party receives or signs off the result.
- [assumption] Emerging-trend analysis, downloadable report formats, and where the good and bad views appear are left to later design stages.
- [assumption] No numeric success target beyond the walkthrough was agreed.
