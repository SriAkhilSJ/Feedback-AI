# Requirements — Feedback AI MVP

**Stage:** Requirements Analysis · **Date:** 2026-11-28 · **Scope:** `mvp`
**Sources:** `ideation/intent-capture/intent-statement.md`, `ideation/scope-definition/scope-document.md`, the brownfield analysis in `aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/` (`business-overview.md`, `architecture.md`, `code-structure.md`), and `inception/practices-discovery/team-practices.md`.

## Intent analysis

The person wants a same-day MVP that ends manual feedback reading: a business drops a folder of CSV exports and presses one button, and the product returns what customers loved and hated most, with recommendations and a report. The delivery stack is the application already in the folder — Vite + React on a FastAPI API and Supabase Postgres. Nothing in the description is excluded, and no capability may ship thin.

## Functional requirements

### FR1 — Authentication and workspace isolation

- **FR1.1** A person can sign up and sign in with an email and password.
- **FR1.2** A signed-in person can create a workspace, becoming its owner.
- **FR1.3** An owner can invite team members and assign each an admin or member role. Role capabilities: an **owner** does everything including deleting the workspace; an **admin** manages members, runs analysis and reads everything; a **member** reads dashboards, feedback and reports, and cannot invite members or run analysis.
- **FR1.4** Every read and write is scoped to the caller's workspace: a business never sees another business's feedback.

### FR2 — CSV folder ingestion

- **FR2.1** The person chooses a folder of CSV files through a folder picker; no server-side path is assumed.
- **FR2.2** Pressing "Run analysis" reads every readable `.csv` file in the chosen folder; files with another extension are ignored. A file that cannot be read (corrupt, locked, not UTF-8) is reported by name and the run continues with the remaining files.
- **FR2.3** A feedback text column is required; date, rating and customer name columns are optional and detected when present. A customer name column is stored for display only and is never included in text sent to the model.
- **FR2.4** A malformed row is skipped and counted per file while every valid row is still processed.
- **FR2.5** Pressing Run analysis while a run is in progress does not start a second run.
- **FR2.6** Re-running over the same folder does not double-count a record: a record is a duplicate when its workspace, feedback text and date match an existing record, or — when the file has no date column — when its workspace, feedback text, file name and row position match a record already imported from that file. A duplicate is skipped and counted.
- **FR2.7** A folder with no readable CSV shows a message and leaves Run analysis disabled; an empty folder is distinct from a failed read. A run in which every row of every file is malformed completes with a "no usable records" message and leaves the dashboard unchanged.

### FR3 — Public feedback form

- **FR3.1** A visitor can submit feedback on a workspace-scoped public page without signing in.
- **FR3.2** The message is required; name and email are optional.
- **FR3.3** An optional name and email are stored with the workspace but never included in text sent to the model.
- **FR3.4** Submissions are limited to five per source address per hour; the sixth is refused with HTTP 429 and a message saying when to retry.
- **FR3.5** The public form is the only unauthenticated write in the product: it appends to the workspace named in its page URL and can read nothing back.

### FR4 — AI analysis

- **FR4.1** Personal data is masked before any text leaves the system: email addresses, phone numbers, @handles, any run of seven or more digits, and any detected customer-name value are replaced.
- **FR4.2** The analysis calls an OpenAI-compatible API, so Google Gemini and OpenAI both work without a code change.
- **FR4.3** Each record receives a sentiment (positive, neutral, negative).
- **FR4.4** Each record receives a category from a fixed set.
- **FR4.5** Recurring complaints are grouped into themes and ranked by frequency first, then by sentiment intensity as the tie-break.
- **FR4.6** Each top view shows every theme above the frequency threshold; there is no fixed count.
- **FR4.7** Emerging trends compare consecutive runs and name themes whose frequency changed.
- **FR4.8** Each recommendation names the theme it addresses and the evidence behind it.

### FR5 — Dashboard analytics

- **FR5.1** The dashboard shows CSAT, NPS and a sentiment-derived satisfaction score, each labelled sentiment-derived where it appears.
- **FR5.2** Top-good and top-bad are equally prominent; each theme carries its category and mention count.
- **FR5.3** Recommendations appear as their own panel, ranked, each tied to its theme.
- **FR5.4** Each screen distinguishes empty, loading, populated, error and partial states.

### FR6 — Reports

- **FR6.1** A report downloads as PDF with sections: summary, satisfaction, loved themes, complaints, recommendations, trends.
- **FR6.2** The same data downloads as a CSV export.
- **FR6.3** Every satisfaction figure in the report is labelled sentiment-derived.

### FR7 — Data export and deletion

- **FR7.1** An owner or admin can export the workspace's feedback records as a CSV, including category and sentiment per record.
- **FR7.2** An owner can delete the workspace, and deleting it removes that workspace's feedback records, issues, recommendations and reports from the store of record.

## Non-functional requirements

- **NFR1** Every authenticated API request validates the session server-side and refuses an unauthenticated caller with 401. The public submission endpoint (FR3.5) is the single documented exception.
- **NFR2** No query, cache key, log line or job crosses workspaces; a missing workspace filter is a defect.
- **NFR3** On a warm instance, with 1,500 records already analysed, the dashboard reaches its final render within 5 seconds at the 95th percentile over 20 consecutive loads on a desktop connection. The free host's ~30-second cold start is excluded from this measure and stated in the UI when it occurs.
- **NFR4** No personal data appears in logs, URLs or error messages, and only masked text leaves the system.
- **NFR5** Every screen is keyboard operable, has a visible focus ring, does not rely on colour alone, and meets 4.5:1 text contrast (WCAG 2.1 AA).
- **NFR6** A failed analysis call surfaces its failure with a retry; the product never substitutes plausible-looking data for real data.
- **NFR7** Whole-repository line coverage stays at or above 80% before merging to `main`, as the team affirmed.
- **NFR8** Layouts work from 320px to 1440px, with navigation collapsing to a menu on small screens.
- **NFR9** `GET /health` returns `status` and `database_connected`, and `database_connected` is true only when a real query against the database succeeds — not when the client merely constructed. A deploy is verified against both fields rather than a bare 200.

## Constraints

- The delivery stack is the existing one: Vite + React, FastAPI, Supabase Postgres. Next.js and TypeScript are not build targets (`scope-document.md`).
- Ingestion for v1 is a folder of CSVs plus one button; there is no per-record upload flow (`scope-document.md`).
- The analysis is the only path that leaves the system, and it must be masked first (`constraint-register.md` C-06).
- The deadline is today; the walkthrough outranks breadth (`intent-statement.md`).

## Assumptions

- The business can export its feedback to CSV — otherwise the only intake is the public form, and the folder path is unusable.
- An OpenAI-compatible key with credit is available — otherwise analysis cannot run at all.
- Postgres is reachable from the API in the deployed configuration — otherwise records have no store of record.
- Representative feedback exists for the walkthrough — otherwise verification runs on synthetic data.
- The rate limit in FR3.4, the 5-second p95 in NFR3, the 320–1440px range in NFR8 and the single-run rule in FR2.5 are engineering targets adopted at this stage, not business rules the person agreed; they are negotiable downstream without returning to this stage.

## Out of scope

The description names no features to exclude, so these are the exclusions the scope document records by name, plus the codebase features v1 does not need (`v1-feature-relevance.md`):

- A mobile application.
- Billing, subscriptions or paid plans.
- Intake integrations other than the CSV folder and the public form: the URL crawler, the inbound webhook, and the integrations page.
- Custom model training or self-hosted models.
- The chatbot question-answering surface.
- The marketing landing page and 3D hero.
- Demo cohort seeding at import.
- The writerless embedding column, `match_feedback_records` RPC, and the `chatbot_conversations`, `chatbot_messages` and `analysis_jobs` tables.
- The sample-load and clear-sample endpoints.

## Open questions

- The exact frequency threshold that qualifies a theme for a top view is set at design time.
- How CSAT and NPS are derived from sentiment (which scores map to which band, and whether they are averaged or aggregated) is a design-time decision; the requirement fixes only that they are sentiment-derived and labelled as such.
- The fixed category set is settled: Product, Pricing, Support, Delivery, Billing, Checkout, Login, Usability, Other — confirmed during User Stories and superseding the ten-domain classifier the codebase currently uses.
- CSAT and NPS are sentiment proxies; whether the business later wants surveyed variants is out of this version.
