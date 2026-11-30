# User Stories — Feedback AI MVP

**Stage:** User Stories · **Date:** 2026-11-28 · **Grouping:** by persona (Q1 B) · **Granularity:** capability-step stories with per-requirement acceptance criteria (Q2 C)
**Sources:** `inception/requirements-analysis/requirements.md`, `personas.md`

## US1 — Workspace owner (Priya)

### US1.1 Sign in and create a workspace
**As** a workspace owner, **I want** to sign up and create my business's workspace, **so that** my team's feedback has a home.
- **Priority:** Must · **Depends on:** none · **INVEST:** independent, small, testable.
- **AC1.1.1** Given no account, when I submit a valid email and password, then I am signed in and offered workspace creation. *(FR1.1)*
- **AC1.1.2** Given a valid name, when I create the workspace, then I become its owner and land on its dashboard. *(FR1.2)*
- **AC1.1.3** Given a taken email or an empty password field, when I submit, then I see which field failed and my typed values are kept. *(FR1.1)*

### US1.2 Invite team members with roles
**As** a workspace owner, **I want** to invite someone as admin or member, **so that** the right people can see the analysis without gaining admin power.
- **Priority:** Must · **Depends on:** US1.1 · **INVEST:** small, valuable, testable.
- **AC1.2.1** Given I am the owner, when I invite an address as admin, then that person appears in the member list with the admin role. *(FR1.3)*
- **AC1.2.2** Given an address already in the workspace, when I invite it again, then I am told and no duplicate row appears. *(FR1.3)*
- **AC1.2.3** Given a signed-in member, when they open the Team screen, then the invite form is absent and the member list is read-only. *(FR1.3)*
- **AC1.2.4** Given a signed-in admin, when they open the Team screen or the dashboard, then both the invite form and the Run analysis action are available. *(FR1.3)*
- **AC1.2.5** Given a signed-in member, when they open the dashboard, feedback or a report, then the workspace's data is visible to them. *(FR1.3)*

### US1.3 Choose a folder and run the analysis
**As** a workspace owner, **I want** to pick a folder of CSVs and press Run analysis, **so that** a day of feedback becomes analysis in one action.
- **Priority:** Must · **Depends on:** US1.1 · **INVEST:** valuable, testable.
- **AC1.3.1** Given no folder chosen, when the dashboard loads, then Run analysis is disabled. *(FR2.1)*
- **AC1.3.2** Given a chosen folder of CSVs, when I press Run analysis, then every readable `.csv` file in it is read. *(FR2.2)*
- **AC1.3.3** Given a CSV with only a feedback text column, when it is read, then it is accepted and the optional columns are treated as absent. *(FR2.3)*
- **AC1.3.4** Given a run already in progress, when I press Run analysis again, then no second run starts. *(FR2.5)*
- **AC1.3.5** Given an empty folder, when I choose it, then Run analysis stays disabled with a message saying the folder has no files. *(FR2.7)*
- **AC1.3.6** Given a folder whose CSV files all fail to read, when I choose it, then Run analysis stays disabled with a different message naming the read failure. *(FR2.7)*
- **AC1.3.7** Given a signed-in member, when the dashboard loads, then the Run analysis action is not offered. *(FR1.3)*
- **AC1.3.8** Given a folder containing a mix of `.csv` and other files, when the run completes, then only the `.csv` files were read. *(FR2.2)*
- **AC1.3.9** Given a CSV with date, rating and name columns present, when it is read, then all three are detected and the name is kept out of model text. *(FR2.3)*

### US1.4 See what the run did
**As** a workspace owner, **I want** a per-file result after a run, **so that** I can tell a clean run from a partial one.
- **Priority:** Must · **Depends on:** US1.3 · **INVEST:** small, testable.
- **AC1.4.1** Given a file with malformed rows, when the run completes, then skipped rows are counted for that file and valid rows are imported. *(FR2.4)*
- **AC1.4.2** Given a corrupt file among readable ones, when the run completes, then that file is named, the run is marked partial, and the other files are processed. *(FR2.2)*
- **AC1.4.3** Given a folder already imported with a date column, when I run again, then a record matching on workspace, text and date is skipped and counted. *(FR2.6)*
- **AC1.4.4** Given a folder already imported with no date column, when I run again, then a record matching on workspace, text, file name and row position is skipped, two rows with identical text in different positions are both kept, and an identical row in a different file is still imported. *(FR2.6)*
- **AC1.4.5** Given every row of every file is malformed, when the run completes, then I see "no usable records" and the dashboard is unchanged. *(FR2.7)*
- **AC1.4.6** Given records containing an email address, a phone number, an @handle, a seven-digit number and a nine-digit number, when the analysis runs, then each is masked in the text the model receives. *(FR4.1)*
- **AC1.4.7** Given a record whose feedback text contains a customer name from the name column, when the analysis runs, then that name is replaced in the model text and still shown in the product. *(FR4.1, FR2.3)*

### US1.5 Judge whether the MVP is ready
**As** a workspace owner, **I want** to run the full walkthrough and see no errors, **so that** I can honestly say the MVP is done.
- **Priority:** Must · **Depends on:** US1.3, US2.1, US2.4, US3.1 · **INVEST:** valuable, testable.
- **AC1.5.1** Given a completed run, when I open the dashboard, then both views, the metrics and the recommendations render without an error. *(FR5.1, FR5.2, FR5.3)*
- **AC1.5.2** Given a completed run, when I download the report, then a PDF and a CSV arrive. *(FR6.1, FR6.2)*
- **AC1.5.3** Given the public form has received a submission, when I run the analysis, then that submission is included. *(FR3.1, FR2.2)*

### US1.6 Export and delete workspace data
**As** a workspace owner, **I want** to export my feedback and delete the workspace, **so that** I control my data.
- **Priority:** Must · **Depends on:** US1.1 · **INVEST:** small, testable.
- **AC1.6.1** Given I am the owner or an admin, when I export, then a CSV of the workspace's records with category and sentiment downloads. *(FR7.1)*
- **AC1.6.2** Given I am the owner, when I delete the workspace, then its records, issues, recommendations and reports are gone from the store of record. *(FR7.2)*
- **AC1.6.3** Given I am a member, when I look for export or delete, then neither is offered. *(FR1.3, FR7.2)*
- **AC1.6.4** Given I am an admin, when I look for workspace delete, then the action is absent and the endpoint refuses my call with a visible error. *(FR1.3, FR7.2)*

## US2 — Analyst (Arjun)

### US2.1 Read both views and the metrics
**As** an analyst, **I want** what customers loved and what they complained about side by side, **so that** I can brief the business in one glance.
- **Priority:** Must · **Depends on:** US1.3 · **INVEST:** valuable, testable.
- **AC2.1.1** Given a completed run, when the dashboard loads, then themes are ranked by frequency with sentiment intensity as the tie-break. *(FR4.5)*
- **AC2.1.2** Given themes above the frequency threshold, when the views render, then every qualifying theme appears with its category and mention count. *(FR4.6, FR4.4)*
- **AC2.1.3** Given the metrics, when they render, then CSAT, NPS and the sentiment score are each labelled sentiment-derived. *(FR5.1)*
- **AC2.1.4** Given both views, when they render, then both headings are at the same level and neither is collapsed by default. *(FR5.2)*
- **AC2.1.5** Given records analysed, when the dashboard renders, then each has a sentiment of positive, neutral or negative, and a neutral result is shown as neutral rather than omitted. *(FR4.3)*
- **AC2.1.6** Given the backend's model-provider environment setting is set to Gemini, when I change only that value to OpenAI and run again, then the analysis completes with no code change. *(FR4.2)*
- **AC2.1.7** Given a completed run, when I inspect any record, then it carries exactly one category from the fixed set — Product, Pricing, Support, Delivery, Billing, Checkout, Login, Usability, Other — and no other value is stored or displayed. *(FR4.4)*

### US2.2 See what to do next
**As** an analyst, **I want** each recommendation tied to the theme it addresses, **so that** I can act instead of guess.
- **Priority:** Must · **Depends on:** US2.1 · **INVEST:** small, valuable.
- **AC2.2.1** Given issue themes, when recommendations render, then each is ranked and names its theme and its evidence. *(FR4.8, FR5.3)*

### US2.3 Track what is changing
**As** an analyst, **I want** to see which themes changed since the last run, **so that** I can spot something getting worse.
- **Priority:** Must · **Depends on:** US2.1 · **INVEST:** testable.
- **AC2.3.1** Given two consecutive runs, when the trends panel renders, then themes whose frequency changed are named. *(FR4.7)*

### US2.4 Download the report
**As** an analyst, **I want** a PDF and a CSV, **so that** I can circulate a summary and keep the raw data.
- **Priority:** Must · **Depends on:** US2.1 · **INVEST:** small, testable.
- **AC2.4.1** Given a completed run, when I download the PDF, then it contains summary, satisfaction, loved themes, complaints, recommendations and trends. *(FR6.1)*
- **AC2.4.2** Given a completed run, when I download the CSV, then it carries the same data. *(FR6.2)*
- **AC2.4.3** Given the report's satisfaction section, when I read it, then the figures are labelled sentiment-derived. *(FR6.3)*

### US2.5 See honest states
**As** an analyst, **I want** empty, loading, error and partial states to say what happened, **so that** I never mistake a failure for a result.
- **Priority:** Must · **Depends on:** US2.1 · **INVEST:** testable.
- **AC2.5.1** Given no analysis yet, when the dashboard loads, then the empty state explains how to start. *(FR5.4)*
- **AC2.5.2** Given the analysis service fails, when the run ends, then the failure is shown with a retry and no substitute data appears. *(NFR6)*
- **AC2.5.3** Given only one view has themes, when the dashboard renders, then the empty side says so and the loaded side stays. *(FR5.4)*
- **AC2.5.4** Given a run in progress, when the dashboard is open, then an inline loading state shows for the panels without replacing the page. *(FR5.4)*

## US3 — Feedback author (Dana)

### US3.1 Submit feedback without an account
**As** a customer, **I want** to submit feedback from a link, **so that** I can say my piece in a minute.
- **Priority:** Must · **Depends on:** US1.1 · **INVEST:** small, valuable.
- **AC3.1.1** Given a workspace's public link, when I open it, then the form appears without a sign-in. *(FR3.1, FR3.5)*
- **AC3.1.2** Given an empty message, when I submit, then I see a field error and my text is kept. *(FR3.2)*
- **AC3.1.3** Given a valid message, when I submit, then I see confirmation and the submission is bound to that workspace only. *(FR3.5)*
- **AC3.1.4** Given any submission, when the response returns, then it carries only an acknowledgement — no workspace data, counts or records. *(FR3.5)*

### US3.2 Know what happens to my details
**As** a customer, **I want** to know my name and email are not analysed, **so that** I can trust the form.
- **Priority:** Must · **Depends on:** US3.1 · **INVEST:** small.
- **AC3.2.1** Given the form, when I read it, then it says name and email are optional and not sent for analysis. *(FR3.3)*
- **AC3.2.2** Given a submission with a name and email, when the analysis runs, then neither appears in the text sent to the model. *(FR3.3, FR4.1)*

### US3.3 Be told when I have submitted too often
**As** a customer, **I want** a clear message when I hit the limit, **so that** I know when to try again.
- **Priority:** Must · **Depends on:** US3.1 · **INVEST:** testable.
- **AC3.3.1** Given five submissions from my address in an hour, when I submit a sixth, then I am refused with HTTP 429 and a message saying when to retry. *(FR3.4)*

## US4 — Platform operator (Sam)

### US4.1 Verify a deploy for real
**As** an operator, **I want** the health check to prove a database query, **so that** a green deploy means working, not constructed.
- **Priority:** Must · **Depends on:** none · **INVEST:** small, testable.
- **AC4.1.1** Given a reachable database, when I call the health endpoint, then `status` is healthy and `database_connected` is true. *(NFR9)*
- **AC4.1.2** Given an unreachable database, when I call it, then `database_connected` is false. *(NFR9)*

### US4.2 Keep tenants apart
**As** an operator, **I want** every workspace-scoped query filtered, **so that** one business can never read another's feedback.
- **Priority:** Must · **Depends on:** none · **INVEST:** testable.
- **AC4.2.1** Given two workspaces, when a user of one requests records, then only their workspace's records return. *(NFR2, FR1.4)*
- **AC4.2.2** Given an unauthenticated request to a workspace-scoped endpoint, when it arrives, then it is refused with 401 — the public submission endpoint excepted. *(NFR1)*
- **AC4.2.3** Given two workspaces, when a user of one reads issues, recommendations or reports, or creates a record, then only their workspace's data is returned and any identifier from the other workspace is refused or yields nothing. *(NFR2)*

### US4.3 Keep failures visible
**As** an operator, **I want** analysis failures logged and surfaced, **so that** a broken provider does not look like a quiet week.
- **Priority:** Must · **Depends on:** none · **INVEST:** testable.
- **AC4.3.1** Given a provider error, when the run completes, then the failure appears in the product and in the logs with its cause. *(NFR6, NFR4)*
- **AC4.3.2** Given any log line, when I inspect it, then no personal data appears. *(NFR4)*
- **AC4.3.3** Given any request, when I inspect its URL and query string, then it carries no email address, phone number or customer name. *(NFR4)*
- **AC4.3.4** Given a failed analysis or a validation failure, when I read the error response body, then it carries no email address, phone number, customer name or @handle. *(NFR4)*

### US4.4 Meet the accessibility and layout baseline
**As** an operator, **I want** every screen keyboard-operable and responsive, **so that** the product is usable and defensible.
- **Priority:** Must · **Depends on:** none · **INVEST:** testable.
- **AC4.4.1** Given any screen, when I navigate by keyboard only, then every action is reachable with a visible focus ring. *(NFR5)*
- **AC4.4.2** Given a 320px viewport, when I use the product, then navigation collapses and nothing is clipped. *(NFR8)*
- **AC4.4.3** Given a 1440px viewport, when I use the product, then content is not stretched beyond its container and nothing overlaps. *(NFR8)*
- **AC4.4.4** Given any status indicator, when I view it, then its meaning is carried by text or an icon and not by colour alone, and text contrast is at least 4.5:1. *(NFR5)*

### US4.5 Keep the suite green at the floor
**As** an operator, **I want** the whole repository above 80% line coverage before merge, **so that** a release is not a guess.
- **Priority:** Must · **Depends on:** none · **INVEST:** testable.
- **AC4.5.1** Given a change ready to merge, when the suite runs, then coverage is at or above 80% over the repository and a red suite blocks the merge. *(NFR7)*

## Story map (walkthrough order)

| Step | Stories |
|---|---|
| Sign in and set up | US1.1, US1.2 |
| Get feedback in | US1.3, US1.4, US3.1, US3.2, US3.3 |
| Analyse and read | US2.1, US2.2, US2.3, US2.5 |
| Prove and hand over | US1.5, US2.4, US1.6 |
| Keep it alive | US4.1, US4.2, US4.3, US4.4, US4.5 |

## INVEST notes

Every story has one actor, one goal and a stated benefit; each is small enough for one Bolt; acceptance criteria are written per sub-requirement so no requirement is lost. US1.5 is deliberately cross-cutting: it is the walkthrough itself and cannot pass without the others.

**Priority note:** all nineteen stories are Must because the person affirmed that nothing in the description may ship thin (`scope-definition-questions.md` Q2 E). Delivery Planning therefore sequences by dependency and by the walkthrough order, and does not use priority to defer any story.
