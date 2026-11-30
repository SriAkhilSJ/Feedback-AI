# Functional Specification — u1-walking-slice

**Stage:** Functional Design · **Unit:** U1 `u1-walking-slice` · **Date:** 2026-11-28
**Stories:** US1.1, US1.2 (the role enforcement it needs), US1.3, US1.4, US1.5, US2.1, US2.2, US2.3, US2.5, US4.1, US4.2, US4.3, US4.5 (the coverage floor is carried by Build and Test)
**Upstream:** `inception/user-stories/stories.md`, `inception/requirements-analysis/requirements.md`, `inception/domain-design/components.md`, `inception/contract-design/contract-summary.md`

This file is the source of truth for workflows and state machines. The entity diagram and rules table below are derived views.

## WF1 — Sign in and create a workspace

1. The person submits credentials to the identity provider.
2. A session token is issued and carried on every subsequent call.
3. If the person has no workspace, the product asks for a business name.
4. Creating the workspace makes the caller its owner and returns the workspace identity.
5. The caller lands on the dashboard in the empty state.

**Failure paths:** invalid credentials → the provider refuses, the form says which field; no session on a later call → 401; a second workspace creation from the same person is allowed but creates a separate tenancy.

## WF2 — Run analysis over a folder

1. The dashboard asks for a folder; the browser picks one and lists its `.csv` files. *(BR1.1)*
2. Run analysis is enabled only when at least one `.csv` exists. *(BR1.6)*
3. The client uploads the files and the API answers **202** with a run identity. *(BR1.8)*
4. The run moves `queued → reading`: each file is parsed, columns detected, rows validated. *(BR1.2, BR1.3, BR1.4)*
5. Unreadable files are named; the run continues with the rest. *(BR1.5)*
6. Each accepted row is deduplicated against the workspace. *(BR2.1, BR2.2, BR2.3)*
7. The run moves `reading → analysing`: each new record is masked, then sent to the model. *(BR3.1–BR3.6)*
8. Results are written as an analysis result per record. *(BR4.2, BR4.3)*
9. Themes are regrouped, ranked and given stable identities. *(BR5.1–BR5.4)*
10. Recommendations are generated for themes in the complaint view. *(BR4.1)*
11. The run ends `completed`, or `completed_no_usable_records` when nothing was imported. *(BR1.7)*
12. The client, polling every 5 s, sees the terminal state and refreshes the dashboard.

**Failure paths:** a second press while running → 409; the provider fails after one retry → `failed` with the cause and a retry action; a member attempts a run → 403.

## WF3 — Read the dashboard

1. The caller's session is validated and the workspace resolved. *(BR7.1, BR7.3)*
2. Themes are ordered by mention count, then intensity. *(BR5.2)*
3. Every theme with at least two mentions is included. *(BR5.3)*
4. The three satisfaction figures are computed or reported as not applicable. *(BR6.1–BR6.3)*
5. Trends compare the current run with the previous one; with one run only, the panel says there is nothing to compare.
6. With no completed run, the empty state explains the first action.

## WF4 — Watch a run without seeing a hang

1. On a 202, the client shows "Reading files…".
2. After 5 s without a terminal state it adds "A cold start can take about 30 seconds."
3. Polling continues until the state is terminal; a network failure shows an inline message with Retry rather than a spinner forever.

## State machines

### ImportRun

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> reading
    queued --> failed: worker restarts before work begins
    reading --> analysing
    reading --> failed: unreadable input or crash
    reading --> completed_no_usable_records: no importable rows
    analysing --> completed
    analysing --> failed: provider error
    completed --> [*]
    completed_no_usable_records --> [*]
    failed --> [*]
```

Text fallback: a run starts queued, moves to reading, then analysing, and ends in exactly one of completed, completed_no_usable_records or failed. Any non-terminal state can reach failed — a provider error, an unreadable input, a crash, or the stall rule BR1.9 clearing a run that stopped making progress. There is no return edge: a retry is a new run.

### Theme

```mermaid
stateDiagram-v2
    [*] --> active
    active --> active: re-seen in a later run
    active --> dormant: absent from the last run
    dormant --> active: seen again
```

Text fallback: a theme is created active, stays active while records keep supporting it, becomes dormant when a run no longer mentions it, and returns to active if it reappears. A dormant theme keeps its identity so a trend can show it coming back.

## Entity relationships (derived from `entities.md`)

```mermaid
erDiagram
    USER ||--o{ MEMBERSHIP : holds
    WORKSPACE ||--o{ MEMBERSHIP : grants
    WORKSPACE ||--o{ FEEDBACK_RECORD : owns
    WORKSPACE ||--o{ IMPORT_RUN : owns
    WORKSPACE ||--o{ THEME : owns
    FEEDBACK_RECORD ||--o| ANALYSIS_RESULT : produces
    THEME ||--o{ THEME_MENTION : supported_by
    FEEDBACK_RECORD ||--o{ THEME_MENTION : supports
    THEME ||--o{ RECOMMENDATION : addresses
    THEME ||--o{ TREND_POINT : measured_by
    IMPORT_RUN ||--o{ TREND_POINT : computed_for
```

Text fallback: a user holds many memberships; a workspace grants many memberships and owns its records, runs and themes. A record produces at most one analysis result and supports many theme mentions. A theme has many mentions, recommendations and trend points; a trend point belongs to one run.

## Rules summary (derived from `rules.md`)

| Group | Covers | Where it bites in this spec |
|---|---|---|
| BR1 | Ingestion | WF2 steps 1–6, 11 |
| BR2 | Duplicate identity | WF2 step 6 |
| BR3 | Masking | WF2 step 7 |
| BR4 | Analysis | WF2 steps 7–10 |
| BR5 | Themes and ranking | WF2 step 9, WF3 steps 2–3 |
| BR6 | Satisfaction figures | WF3 step 4 |
| BR7 | Session, roles, tenancy | WF1, WF3 step 1, WF2 failure paths |
| BR8 | Health and failures | WF2 failure paths, WF4 |

## Business scenarios

**Happy path.** A person signs in, creates a workspace, chooses a folder of 1,200 rows, presses Run analysis, watches it move through reading and analysing, and reaches a dashboard showing two ranked views, three labelled figures, recommendations and a first-run trends message.

**Unhappy paths.** A corrupted file among ten: nine are read, the tenth is named, the run completes as partial with both skip counts. A re-run of the same folder: nothing is double-counted and the duplicate count is reported separately from malformed rows. A provider outage: the run fails with a cause and a retry, and no fabricated sentiment appears. A second workspace: its records are invisible to the first, in the list, in the export and in the theme counts.

**Concurrency.** Two presses of Run analysis: the second is refused with 409. Two members browsing while a run finishes: the dashboard shows the previous run's data until the new one completes, never a half-written state.
