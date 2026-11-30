# Scope Document

**Stage:** Scope Definition & Prioritization · **Date:** 2026-11-28 · **Scope:** `mvp`
**Upstream:** `ideation/intent-capture/intent-statement.md`, `ideation/feasibility/feasibility-assessment.md`, `ideation/feasibility/constraint-register.md`

## Purpose

This document fixes what the MVP includes, what order it is built in, and what would count as scope loss. It takes the walkthrough from the intent statement as the definition of value, and the feasibility assessment as the technical boundary.

## In scope

| Capability | What it must do | Priority |
|---|---|---|
| Business authentication and workspaces | An owner signs up, creates a workspace, and invites team members with admin and member roles. A business sees only its own feedback. | Must |
| CSV folder ingestion | The app reads a folder of CSV files and processes every file when one button is pressed, reporting per-file errors instead of failing silently. | Must |
| Public feedback form | A visitor submits feedback on a public page and the submission appears in that workspace's dashboard. | Must |
| AI analysis | An OpenAI-compatible client produces sentiment, categories, recurring complaints, emerging trends and improvement recommendations, after personal data is masked. | Must |
| Dashboard analytics | Top-good and top-bad views, ranked by frequency and sentiment intensity, plus CSAT, NPS and a sentiment-derived satisfaction score. | Must |
| Downloadable reports | A report downloads from the dashboard covering the analysed feedback. | Must |

## Out of scope

No capability was excluded by the person (`intent-capture`, `Initial Scope Signal`; `scope-definition-questions.md` Q2 answer E). The only true exclusions are things the product description never names:

- A mobile application — never described.
- Billing, subscriptions or paid plans — never described.
- Intake integrations other than the CSV folder and the public form — never described.
- Custom model training or self-hosted models — never described; an OpenAI-compatible provider serves both Gemini and OpenAI.

Because nothing was excluded, no feature may be dropped or thinned without the person saying so. Q2 answer E explicitly rejects the four "ship thin" options.

## Build order

Dependency-first, as answered in `scope-definition-questions.md` Q1 A:

1. **Workspace and data model** — tenant boundary, accounts, roles, feedback record.
2. **Ingestion** — the CSV folder, the run button, the public form, one ingestion contract.
3. **Analysis** — masking, the OpenAI-compatible call, sentiment, categories, recurring complaints, trends, recommendations.
4. **Dashboard** — top-good and top-bad views, satisfaction metrics.
5. **Reports** — the downloadable output.

Nothing later in that order can be claimed until the step before it runs on real data.

## Scope-versus-timeline tension (accepted)

The person chose both "no fixed hour" (Q3 B) and "every capability complete" (Q2 E), against a same-day deadline recorded in the intent statement and feasibility assessment. Those three facts can coexist only if the build proceeds in the order above with no rework. This is recorded as a scope risk, not resolved by cutting anything: the prioritisation stays Must for all six capabilities, and the risk is carried into the RAID log.

## MoSCoW summary

- **Must have:** all six capabilities above.
- **Should have:** none recorded separately; role administration beyond owner-invites-member is the only candidate and is already covered by the Must item.
- **Could have:** none recorded.
- **Won't have this time:** the four never-described items under "Out of scope".

## Success boundary

The scope is complete when the walkthrough passes: sign up, create a workspace, press the button over the CSV folder, see top-good and top-bad views with satisfaction metrics, submit the public form and see the submission, download a report, and judge the recommendations useful — with no step stopping on a visible error.
