# User Flow — Rough Mockups

**Stage:** Rough Mockups · **Date:** 2026-11-28
**Upstream:** `ideation/intent-capture/intent-statement.md`, `ideation/scope-definition/scope-document.md`, `ideation/scope-definition/intent-backlog.md`, and the constraints in `ideation/feasibility/constraint-register.md` (C-04, C-06, C-07, C-12).

## Flow 1 — Owner runs the analysis (the walkthrough)

```
Landing
  └─> Sign up / Sign in ──fail──> error on form ──retry──> Sign in
        └─> Create workspace ──invalid──> field error ──retry──> Create workspace
              └─> Dashboard (empty state, no folder chosen)
                    └─> [Choose folder]  (picks a folder of CSV files)
                          └─> folder has no CSV ──> message; Run stays disabled
                          └─> folder ready ──> [Run analysis] becomes enabled
                                └─> [Run analysis]
                                      ├─ no CSV in folder ──> message; stay on screen
                                      ├─ per-file error ──> file-level note, other files processed
                                      ├─ service failure ──> "did not respond" + Retry
                                      └─ complete ──> row counts, dashboard refreshes
                                └─> Dashboard (loading → populated)
                                      ├─ Satisfaction cards (CSAT, NPS — both
                                      │    labelled sentiment-derived — and score)
                                      ├─ Top-good panel (themes + categories)
                                      ├─ Top-bad panel (themes + categories)
                                      ├─ Recommendations (with the theme each addresses)
                                      └─ Emerging trends
                                            └─> [Download report]
                                                  ├─ error ──> message + Retry
                                                  └─ ready ──> report downloads
                                                        └─> person judges the
                                                            recommendations useful
```

**Success outcome:** the person sees both views, the categories, the three satisfaction measures, the recommendations, and a downloaded report without a single error step — then judges the recommendations useful.

**Error paths and recovery**

| Condition | What the person sees | Recovery |
|---|---|---|
| Wrong password | "Email or password is incorrect." above the form | Retry in place |
| Workspace name missing | Field-level message, typed value kept | Fix and resubmit |
| No folder chosen yet | Both controls visible; Run analysis disabled | Press Choose folder |
| Chosen folder has no CSV | "That folder has no CSV files. Choose another." | Pick a different folder |
| One malformed CSV row | Count of skipped rows per file | Nothing to do; valid rows imported |
| AI call fails | "The analysis service did not respond." with Retry | Retry the run |
| Report cannot generate | Message plus Retry | Retry |
| Member without permission presses Run | Read-only explanation; the action is hidden, not shown then refused | Ask an admin |

## Flow 2 — A customer submits public feedback

```
Public link (workspace-scoped)
  └─> Feedback form
        ├─ empty message ──> validation message, typed text kept
        ├─ submit ──> success message
        └─ rate limited ──> message with when to retry
              └─> submission appears under "Recent submissions"
                    └─> next Run analysis includes it
```

**Success outcome:** the submission is visible in the workspace and appears in the next analysis.

## Flow 3 — Invite a team member (Team screen)

```
Dashboard ──> [Team] ──> Invite form (email + role)
   ├─ admin signs in ──> invite form visible
   │     ├─ already a member ──> message, no duplicate row
   │     ├─ invalid email ──> field error, typed value kept
   │     └─ invited ──> row appears with role; invite sent confirmation
   └─ member signs in ──> member list read-only, invite form hidden
         └─> attempt to reach an admin action ──> read-only explanation
```

**Success outcome:** a second person signs in to the same workspace and sees the same feedback data; a different workspace never sees it.

## Information architecture

```
Feedback AI
├── Sign in / Sign up            (unauthenticated)
├── Create workspace             (first run only)
├── Dashboard                    (default landing)
│   ├── Run analysis (folder status + button)
│   ├── Satisfaction metrics (CSAT, NPS, sentiment score)
│   ├── Top-good panel (themes + categories)
│   ├── Top-bad panel (themes + categories)
│   ├── Recommendations
│   ├── Emerging trends
│   └── Download report
├── Feedback
│   ├── Folder detail and per-file results
│   ├── Run analysis (secondary entry)
│   └── Recent public submissions
├── Team
│   ├── Members table with roles
│   └── Invite form (admins only)
└── Public feedback form         (workspace-scoped, unauthenticated)
```

Navigation is hub-and-spoke from the dashboard, three levels at most, and every authenticated screen is one click from the dashboard.

## Decision points the design depends on

- The run button sits on the dashboard (`rough-mockups-questions.md` Q4 confirmed default), and the Feedback screen offers the same folder choice and run action for detail work.
- v1 ingestion is the user choosing a folder of CSV files, then pressing Run analysis; Run stays disabled until at least one CSV is found (confirmed by the person after the blueprint preview).
- The dashboard leads with the summary and shows top-good and top-bad as equal panels, each theme carrying its AI category (`intent-statement.md` requires both views and categories).
- Recommendations are a first-class surface on the dashboard and in the report (`scope-document.md` Must list; IB-10).
- Satisfaction metrics are labelled sentiment-derived wherever they appear, screen and report (`constraint-register.md` C-12).
- A public submission and a CSV row enter the same analysis path, so the dashboard shows one combined result (C-04).
- Personal data is masked before the analysis call; the public form says so (`constraint-register.md` C-06).
- Every screen shows only the active workspace's data, and the workspace name stays visible in the header (C-07).
