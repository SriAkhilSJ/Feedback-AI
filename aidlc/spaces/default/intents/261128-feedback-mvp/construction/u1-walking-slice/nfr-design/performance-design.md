# Performance Design — u1-walking-slice

**Stage:** NFR Design · **Unit:** U1 · **Date:** 2026-11-29

| NFR target | Design response |
|---|---|
| PR-1 dashboard ≤ 5 s warm, 1,500 records | one query per panel, no N+1; themes and mentions pre-aggregated on write, so the dashboard reads a ranked list rather than joining records |
| PR-2 cold start excluded | the UI states the cold start after 5 s of waiting; no retry storm |
| PR-3 poll ≤ 300 ms | the poll reads one run row and its file rows; the run executes off the request thread |
| PR-4 masking ≤ 5 ms per 1,000 chars | five compiled regexes and one literal replacement; no dynamic pattern construction per call |
| PR-5 provider call bounded | 30 s connect, 60 s read, one retry with backoff |
| PR-6 ranking ≤ 200 ms | rank in memory over the theme list for one workspace; no cross-workspace scan |
| PR-7 PDF ≤ 10 s | generated on demand from the already-computed dashboard read |

## Pre-aggregation

`mentionCount` and `lastRunMentionCount` are written during the run **against that run's identity**, and the dashboard reads only the counts belonging to the last completed run. That keeps PR-1 true as records grow without letting a half-written run show through, which NFR6.4 and BR5.8 forbid.

## What is deliberately absent

- No cache: at 1,500 records the query is the fast path, and a cache introduces invalidation questions the deadline cannot answer.
- No index tuning beyond workspace-scoped indexes: index design follows the query the dashboard actually issues, in Code Generation.
