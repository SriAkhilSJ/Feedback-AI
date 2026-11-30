# Scalability Design — u3-team-and-data

Requirements: NFR11.18–NFR11.23 (`../nfr-requirements/scalability-requirements.md`).

## The one ceiling, and why it is 50,000

| Value | Records | Pages | Time warm | File | Judgement |
|---|---|---|---|---|---|
| 20,000 | ~100 | ~50 s | ~20 MB | safe against any proxy timeout, but refuses a workspace the product calls normal |
| **50,000** | ~250 | **≤160 s** | **~50 MB** | **chosen** — the largest workspace the product claims to serve, exported in one file |
| none | — | — | — | **rejected**: a stream that simply ends is a silently short file |

Past the ceiling the route answers `413` with the record count and the way forward,
rather than producing half a file. The count is one cheap `count(*)` with the
workspace predicate, taken before the stream starts.

**`NFR11.3` is `Deferred`**: nothing in this repository can measure 160 s, because
there is no test database and no seeded workspace. The ceiling is a design judgement
until Build and Test measures it, and the report says so rather than claiming a
verification it does not have.

## Growth

| Object | Grows with | Bound |
|---|---|---|
| Export memory | one page | 200 rows, ≤ ~4 MB, independent of workspace size |
| Export time | records | linear; two reads per page |
| Delete time | records × themes | the cascade, indexed by migration 006 |
| Everything stored | nothing | this Unit stores no export and no log of one |

## Concurrency

| Situation | Behaviour |
|---|---|
| Two exports at once | both stream; each holds one page. Memory is 2 × ~4 MB, not 2 × the file |
| An export while a run writes analyses | the run id is pinned before the first page; the export describes one run |
| A delete while an export streams | the export's reads start failing as rows vanish; the file is truncated and the download reports it. Acceptable: deleting a workspace while exporting it is a person contradicting themselves |
| A delete while another delete runs | the second finds nothing to delete and is refused (403 `create_workspace` after the cascade; BR10.11 amended) |

## The cascade's real cost

A workspace delete is not one statement's work. Postgres runs nine `DELETE … WHERE
workspace_id = $1` legs, and then one lookup per deleted row for the legs that
reference a row rather than a workspace. Migration 006 exists for the second kind:
`theme_mentions(feedback_id)` had no index leading on `feedback_id`, so deleting
20,000 records meant 20,000 sequential scans of a table that grows with records ×
themes.

That is the difference between "delete works" and "delete times out on a free
instance", and it is why the migration is part of this Unit rather than an
optimisation later.
