# Unit Test Instructions — u3-team-and-data

## How this Unit's tests are shaped

| Layer | Runs against | Proves | In `check.ps1` |
|---|---|---|---|
| Unit | pure functions | the neutraliser, the role and owner-target checks, the eight-column writer | yes |
| Contract | `TestClient` with the existing in-memory double | every status, every body, the header, the 404-before-400 order, the stream's first bytes | yes |
| SQL | a real Postgres with 001–006 (`requires_test_db`) | paging at volume, flat memory, the delete's cost, and that the indexes exist | skipped, and reported **unproven** |

## Fixtures to add (`backend/tests/conftest.py`)

| Fixture | Provides |
|---|---|
| `owner_session_export` | the existing owner session, plus a workspace whose slug is 16 hex |
| `member_session_export` | a session whose membership role is `member` |
| `admin_session_export` | a session whose membership role is `admin` |
| `records_with_analysis` | six records, four with an analysis for the last completed run, two without |
| `workspace_without_run` | records and no completed run — the state every workspace starts in |

## Cases

### `test_csv_safety.py`

| Case | Assertion |
|---|---|
| `=SUM(A1)`, `+1`, `-1`, `@x`, a leading tab, a leading CR | each is returned with a leading `'` |
| a value already starting with `'` | unchanged — a second export cannot stack quotes |
| a value with a comma, a quote, a newline | returned unchanged by the neutraliser; `csv.writer` does the quoting |
| `None` | an empty string, not `"'None'"` |

### `test_members.py`

| Case | Assertion |
|---|---|
| a member changes a role | 403 |
| an admin changes a role | 200, the role changes |
| any role changes the **owner's** role | 403, and the role is unchanged |
| an owner removes themselves | 403 |
| a member leaves | 204, the membership is gone |
| a membership in another workspace | 404, never 403 |
| a caller reads the member list of a foreign workspace | 404 |

### `test_records_export.py`

| Case | Assertion |
|---|---|
| an owner exports | 200, `text/csv`, the filename is `<slug>-records-<date>.csv` |
| the first bytes | the UTF-8 BOM, then `id,text,submitted_at,rating,customer_name,source,category,sentiment` |
| an admin exports | 200 |
| a member exports | 403, the message names the role |
| no session | 401 |
| a workspace with no completed run | 200, eight columns, `category` and `sentiment` empty |
| a record with `=SUM(A1)` as its text | the cell reads `'=SUM(A1)` |
| a text containing a comma, a quote and a newline | one quoted field, round-tripped by `csv.reader` to the original |
| six records, four analysed | six data rows, four with a category |

### `test_workspace_delete.py`

| Case | Assertion |
|---|---|
| an owner with the right `?confirm=` | 204; the workspace and its records are gone |
| an owner with a wrong `?confirm=` | 400, `field: confirm`, and the workspace still exists |
| an admin | 403, and the workspace still exists |
| a member | 403 |
| an owner naming **another** workspace's id | 404, **before** any load — asserted by a double that records whether the row was read |
| a second identical request | 403 `create_workspace` (the membership cascaded with the workspace; BR10.11 amended) |
| no `?confirm=` at all | 400, not 500 |

### `test_records_export_sql.py` (`requires_test_db`)

| Case | Assertion |
|---|---|
| 10,000 records, paged by 200 | every id appears exactly once; the last page is empty |
| the same export twice | identical bytes apart from the filename date |
| peak memory while exporting | flat as the record count grows (measured, not asserted) |
| a 5,000-record workspace deleted | completes within a few seconds |
| `pg_indexes` for `public` | every index migration 006 names exists |

## What "done" means here

`check.ps1` green — lint, build, compile, all tests, backend coverage ≥ 80% — and the
three SQL claims reported honestly as **passed** or **unproven**. Never "skipped and
counted as green".
