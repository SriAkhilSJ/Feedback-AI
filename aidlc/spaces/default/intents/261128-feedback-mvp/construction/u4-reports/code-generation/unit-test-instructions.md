# Unit Test Instructions — u4-reports

**Test strategy:** Standard. **Methodology:** custom (scenarios first, then the layer, then
its unit and contract tests). **Runner:** `python -m pytest backend/tests` from the
repository root — already installed and already green (264 passed, 8 skipped).

**Unit-scoped command:**

```
python -m pytest backend/tests/test_reports.py backend/tests/test_dashboard_fields.py -q
```

## The layers, in the order the contract puts them

| Layer | Test file | What it must prove |
|---|---|---|
| Business logic (pure) | `test_reports_compose.py` | six sections from a payload; the three `n/a` shapes; the three trend branches; precision; one fact list per section |
| Renderers | `test_reports_render.py` | PDF starts `%PDF`; CSV starts with the header; one fact list yields both; the two hostile titles; no `&amp;` in the CSV; a number is not neutralised |
| API / endpoint | `test_reports_route.py` | 401, 403 (role and multi-workspace), 409, 422, 200 for both formats; headers; the outcome log lines |
| Data access | `test_reports_route.py` (recording double) | exactly one count read, two one-row date reads, every read scoped, no unbounded `feedback_records` read |
| U1 fields (step 1) | `test_dashboard_fields.py` | `startedAt`/`finishedAt` from the run row; `previousRunId` from `_previous_completed_run`; `None` vs absent |

## The scenarios, written before the work

| # | Given | When | Then |
|---|---|---|---|
| S1 | a completed run with three loved themes, two complaints, one recommendation, one trend | the PDF is composed | six sections, in order, each with a heading and its rows |
| S2 | the same run | the CSV is composed | every fact the PDF prints is a row, `no_data` only where a section is empty |
| S3 | metrics whose every figure is `None` | section 2 is composed | each figure reads `n/a — no analysed records`; none reads `0` |
| S4 | a neutral-only run (CSAT genuinely 0.0) | section 2 is composed | `0.0%` — a measurement, distinguishable from S3 |
| S5 | `previousRunId` absent / `null` / naming a run with no points | section 6 is composed | three different sentences, never conflated |
| S6 | a theme titled `reply to <support@example.com> please` | both formats are composed | the title prints character for character in both |
| S7 | a theme titled `<b>unclosed` | the PDF is composed | `200`, the title intact, no exception |
| S8 | a trend of −12.5 | the CSV row is written | the cell is the number −12.5, not `'-12.5` |
| S9 | a record whose text is an email and whose name column is a person | both formats are composed | neither appears in either file |
| S10 | no session / a member-refused role / a workspace with no run | the route is called | 401 / 403 / 409, with the envelope and no partial file |
| S11 | a workspace with 5,000 records | the metadata reads run | one count read and two one-row reads — never the rows |
| S12 | a 500-theme payload | compose + render | peak under 64 MB, composition under 200 ms |

## Rules this Unit's tests follow

- **No byte-for-byte PDF comparison.** The generation time is inside the document. Assert
  markers, counts and structure.
- **No PDF text extraction.** It would need a parser this Unit will not add; the escaped
  composer strings and the 200 are what is asserted, and the gap is recorded.
- **Every test file covers a happy path plus at least two error or edge cases.**
- **A test that would pass with the behaviour deleted is a defect.** The two scoping tests
  and the `_cell` type guard were written that way after a reviewer proved the first versions
  could not fail.
