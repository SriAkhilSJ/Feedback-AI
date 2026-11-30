# Logical Components — u1-walking-slice

**Stage:** NFR Design · **Unit:** U1 · **Date:** 2026-11-29

The Unit's code is organised into these modules. They are logical components inside one deployable, not services.

| Module | Responsibility | Public surface |
|---|---|---|
| `session` | read and validate the token; resolve workspace and role | `resolve_session`, `assert_role` |
| `workspace_scope` | the only place a table is filtered by workspace | `scope(session, table)` |
| `intake` | read files, detect columns, validate rows, deduplicate | `run_folder`, `read_file` |
| `masking` | the only egress transform | `mask(text, customer_name)` |
| `analysis` | build the payload, call the provider, parse the result | `analyse(record)` |
| `themes` | group, rank, threshold, keep identity | `rebuild_themes(workspace, run)`, `ranked_views(workspace)` |
| `metrics` | the three satisfaction figures | `satisfaction(workspace)` |
| `runs` | run lifecycle, heartbeat, stall rule, and the current-run resolver | `start_run`, `run_status`, `current_run(workspace)` |
| `submissions` | the unauthenticated public write and its limiter (C5, SR-8) | `submit(slug, payload)` |
| `membership` | invite, role change, removal (C5, C6) | `invite`, `change_role`, `remove` |
| `workspace_lifecycle` | workspace creation and deletion (C6) | `create`, `delete` |
| `dashboard` | compose the read for the screen and the report from **one** resolved run | `dashboard(workspace)` returns `{ runId, ... }` |
| `health` | the probe | `health()` |

## Dependency direction

```mermaid
flowchart LR
    ROUTES["routes"] --> SESSION["session"]
    ROUTES --> DASH["dashboard"]
    ROUTES --> RUNS["runs"]
    ROUTES --> HEALTH["health"]
    RUNS --> INTAKE["intake"]
    INTAKE --> ANALYSIS["analysis"]
    ANALYSIS --> MASK["masking"]
    RUNS --> THEMES["themes"]
    DASH --> THEMES
    DASH --> METRICS["metrics"]
    SESSION --> SCOPE["workspace_scope"]
    INTAKE --> SCOPE
    THEMES --> SCOPE
    METRICS --> SCOPE
    DASH --> SCOPE
```

Text fallback: routes call session, dashboard, runs, submissions, membership, workspace_lifecycle and health. A run drives intake, which hands each record to analysis; analysis calls masking before the provider. After intake the run calls themes. The dashboard composes themes and metrics. Every module that touches a table depends on workspace_scope; the public write depends on `scope_public`, which takes the workspace from the URL slug instead of a session. Nothing depends on a route.

## The rule these boundaries enforce

`masking` and `analysis` are the only modules that can reach the provider, and only `analysis` holds the client. `workspace_scope` is the only module that filters by workspace. If either rule is broken, the dependency graph shows it.

## What is not here

No cache module, no queue module, no metrics module. Each was considered and rejected in `nfr-requirements/tech-stack-decisions.md`.
