# Scalability Requirements — u1-walking-slice

**Stage:** NFR Requirements · **Unit:** U1 · **Date:** 2026-11-29

| ID | Requirement | Target | Note |
|---|---|---|---|
| SC-1 | Records per workspace | 50,000 without a redesign | paging exists from day one; the walkthrough uses ~1,500 |
| SC-2 | Concurrent analysts per workspace | 10 | reads dominate; no locks on the dashboard path |
| SC-3 | Ingest size per run | no cap on file count or rows; every readable `.csv` is read, and memory is bounded by processing one file at a time | FR2.2, BR1.1 require every file, so a cap would silently drop feedback |
| SC-4 | Horizontal scaling | not required for v1 | a single Uvicorn worker, by the host's limit |
| SC-5 | Growth path | records and themes partition by workspace, so a read replica can be added without a schema change | recorded so the next decision has a door |

## Explicit non-goals

- No sharding, no queue, no cache: each would be untested complexity at this volume.
- No streaming ingestion: the folder arrives as a set of files, and the run is a bounded batch.

## The constraint that matters

The process runs one worker and sleeps when idle, so nothing may depend on process-local state surviving a request. This is why the in-memory store is removed and the run's state lives in the database, where a poll from any worker can read it.
