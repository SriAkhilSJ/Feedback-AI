# Scalability Design — u1-walking-slice

**Stage:** NFR Design · **Unit:** U1 · **Date:** 2026-11-29

| Target | Response |
|---|---|
| SC-1 50,000 records per workspace | every list is paged; aggregates are pre-computed on write; no endpoint loads a full record set |
| SC-2 10 concurrent analysts | reads are independent queries with no locks; the only write lock is the run row |
| SC-3 every readable CSV | files are processed one at a time, so memory is bounded by one file, not by the folder |
| SC-4 one worker | nothing depends on process-local state; the run's state and heartbeat are rows |
| SC-5 growth path | entities already carry workspace identity, so a read replica or a partition key can be added without a schema change |

## The invariant that makes scaling possible

Every table that holds feedback, themes or runs carries a workspace identity. That is what allows both the filter and any future partition to be mechanical rather than a redesign.

## Explicit non-goals

No sharding, no queue, no cache, no streaming ingestion. Each is a second system to operate, and the measured volume does not justify it.
