# Intent Capture — Questions

## Sources

- [desc] Initial description: "review the whole folder and state problem and solution and let's build MVP and get this project done"
- [scope] Workflow-selected scope: `mvp`.

## Q1. [Product] Which stack does the MVP actually ship on?

The folder already holds a Vite + React frontend and a FastAPI backend, but your goal names Next.js, TypeScript and Tailwind. Those are different frontends, and the answer decides how much of the existing app survives.

- A. Rebuild the frontend on Next.js + TypeScript + Tailwind, keep FastAPI + PostgreSQL as the API and database
- B. Keep the existing Vite + React frontend and only extend it; treat the Next.js/TypeScript list as aspirational
- C. Rebuild both the frontend and the API cleanly on the stated stack (Next.js, FastAPI, PostgreSQL)
- D. Migrate incrementally: new screens in a Next.js app, existing pages left as they are
- E. Not yet defined
- X. Other (please specify)

[Answer]: B. Keep the existing Vite + React frontend and only extend it — the folder as it stands is the source of truth

## Q2. [Product] What single walkthrough proves the MVP is done?

This becomes the acceptance test the whole build is measured against, so it has to be a sequence someone can actually perform in order.

- A. Sign up, create a workspace, upload a CSV of feedback, open the dashboard, see sentiment, categories, top complaints and top praise, and download a report — with no errors along the way
- B. All of A, plus a visitor submits the public website feedback form and the submission appears in the dashboard
- C. All of A, plus the AI recommendations are shown and judged useful by the person
- D. All of A, B and C together
- E. Not yet defined
- X. Other (please specify)

[Answer]: D. All of A, B and C together

## Q3. [Product] What makes a remark one of the "top good" or "top bad" ones?

Showing a ranked list needs a ranking rule, otherwise nobody can tell whether the top items really are the top ones. This decides what the dashboard and reports call the top issues and the top praise.

- A. Frequency: how many feedback records mention the same theme
- B. Sentiment intensity: how strongly negative or positive the AI scores the records
- C. Frequency and recency together: what is both common and recent
- D. The AI's own ranking, with a fixed top N (for example the top five) shown per view
- E. Not yet defined — let the AI decide and document it later
- X. Other (please specify)

[Answer]: A, B. Frequency and sentiment intensity together

## Q4. [Product] Who signs in, and how is a workspace scoped?

This fixes the tenant boundary the whole product depends on: who can see which feedback, and whether a business can serve itself.

- A. One business per account with an isolated workspace; an owner invites team members with admin and member roles
- B. One business per account with an isolated workspace; a single user role only
- C. Multiple workspaces per account, each isolated from the others
- D. An internal single-organisation tool: staff accounts only, no self-serve signup
- E. Not yet defined
- X. Other (please specify)

[Answer]: A. Normal auth — one business per account with an isolated workspace; an owner invites team members with admin and member roles

## Q5. [DevSecOps] How may customer feedback reach the AI model?

Feedback text can carry personal data. This decides whether the AI analysis calls an external provider, and what leaves your system.

- A. An external LLM API is fine, provided personal data is masked or stripped before it is sent
- B. An external LLM API is fine with the raw feedback text
- C. The AI must run on infrastructure we control (self-hosted or open model)
- D. No provider chosen yet — recommend one that fits the privacy constraints
- E. Not yet defined
- X. Other (please specify)

[Answer]: A. An external LLM API is fine, provided personal data is masked or stripped before it is sent

## Q6. [Delivery] Who decides the MVP is ready for real business testing, and on what evidence?

A clear answer here is what turns "done" from your own judgement into a sign-off someone else can check.

- A. Only me — I run the walkthrough myself and judge it
- B. A mentor or supervisor at the company reviews the running app
- C. The company's own staff use it on real feedback for a short trial period
- D. Real pilot users outside the company try it
- E. Nobody external — the deadline is only my own completion date
- X. Other (please specify)

[Answer]: A. Only me — I run the walkthrough myself and judge it

## Q7. [Product] What is explicitly out of this first version? (select all that apply)

Naming the boundary now stops scope from creeping back in during design and build.

- A. No billing, subscriptions, or paid plans
- B. No intake integrations beyond CSV upload and the public website form (no email, chat, Slack, or social)
- C. No mobile app
- D. No custom model training or self-hosted models
- E. Nothing excluded — everything in the description is in scope
- X. Other (please specify)

[Answer]: E. Nothing excluded — everything in the description is in scope

## Q8. [Product] Which customer satisfaction metric must the dashboard show?

The description asks for customer satisfaction metrics without naming one, and each choice implies a different data field and calculation.

- A. CSAT from an explicit rating captured with the feedback
- B. NPS from a recommend-score question
- C. A sentiment-derived satisfaction score, computed from the AI analysis
- D. Not required in this first version
- E. Not yet defined
- X. Other (please specify)

[Answer]: A, B, C. CSAT, NPS and a sentiment-derived score — all three

## Consolidated Summary Confirmation

- The product is an AI feedback intelligence platform: feedback arrives by CSV upload and through a public website form, and the AI turns it into sentiment, categories, recurring complaints, emerging trends and improvement recommendations, with analytics and downloadable reports.
- The customer is a business whose staff cannot read all its incoming customer feedback by hand; the platform removes that manual reading.
- The MVP extends the app that already exists in the folder — Vite + React frontend, FastAPI API, PostgreSQL. The Next.js / TypeScript / Tailwind list is aspirational, not a rebuild.
- Done is one walkthrough with no errors along the way: sign up, create a workspace, upload a CSV, see sentiment, categories, top complaints and top praise, download a report; a visitor submits the public website form and the submission appears in the dashboard; and the AI recommendations are shown and judged useful.
- "Top" means frequency and sentiment intensity together, and each view shows every theme above a frequency threshold — there is no fixed count.
- Authentication is standard: one business per account with an isolated workspace, and an owner who invites team members with admin and member roles.
- Feedback reaches an external LLM API only after personal data is masked or stripped.
- CSAT and NPS are both derived from the AI sentiment, with no extra fields captured at upload or on the form.
- You alone judge that the MVP is ready, by running the walkthrough yourself.
- Nothing in the description is excluded from this first version.
- The trigger is a submission or demo deadline today.

- Looks correct
- Request changes

[Answer]: Looks correct

## Assumption Confirmation

The draft artifacts carry these assumptions:

- [assumption] The feedback analysed is the business's own customers' feedback; no separate end-customer audience is modelled.
- [assumption] The trigger is a deadline the person is working to; no external party receives or signs off the result.
- [assumption] Emerging-trend analysis, downloadable report formats, and where the good and bad views appear are left to later design stages.
- [assumption] No numeric success target beyond the walkthrough was agreed.

- A. Accept assumptions
- B. Convert to follow-up questions

[Answer]: A. Accept assumptions

## Q9. [Product] Who is the customer, and what pain is being solved?

The rebuilt questions asked what to build but never asked who hurts today, and the problem statement needs a confirmed answer.

- A. A business whose staff cannot read all its incoming customer feedback by hand — the platform removes that manual reading
- B. A business that receives complaints but cannot tell which ones matter most — the platform ranks them
- C. A business whose feedback reporting is slow and manual — the platform automates the reports
- D. Several of these together
- E. Not yet defined
- X. Other (please specify)

[Answer]: A. A business whose staff cannot read all its incoming customer feedback by hand — the platform removes that manual reading

## Q10. [Product] Where do the CSAT rating and the NPS score come from?

Neither the CSV upload nor the public website form captures a rating or a recommend score today, so the dashboard has no source to compute them from.

- A. Add a star rating and an NPS question to the public website form, and accept both as optional CSV columns
- B. Derive both from the AI sentiment, with no extra fields captured
- C. Only CSAT from the form; NPS is out of this version
- D. Keep both metrics but let a later design stage decide how they are captured
- E. Not yet defined
- X. Other (please specify)

[Answer]: B. Derive both from the AI sentiment, with no extra fields captured

## Q11. [Product] How many "top" items does each view show?

Ranking by frequency and sentiment is defined, but a view still needs to know how many items to show before "top" can be checked.

- A. Five per view, fixed
- B. Ten per view, fixed
- C. Configurable by the user, defaulting to five
- D. Everything above a frequency threshold, with no fixed count
- E. Not yet defined
- X. Other (please specify)

[Answer]: D. Everything above a frequency threshold, with no fixed count

## Q12. [Delivery] What triggered this work, and when is it due?

The trigger and the date are what make the Initiative Trigger section a real answer rather than a restatement.

- A. A submission or demo deadline today
- B. A deadline within a few weeks
- C. No fixed date — ship when the walkthrough passes
- D. An opportunity: the build is close enough to finish that finishing it is worth it
- E. Not yet defined
- X. Other (please specify)

[Answer]: A. A submission or demo deadline today
