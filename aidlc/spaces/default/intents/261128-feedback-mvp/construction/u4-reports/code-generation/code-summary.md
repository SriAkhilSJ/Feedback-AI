# Code Summary — u4-reports

**Built:** the six-section PDF, the report CSV, and the three additive C7 fields they need
from U1's dashboard read. **Suite:** 307 passed, 8 skipped, backend coverage 94.83%.
**Verified against the live project:** a real report for `ws-ee13a9034ddd` — 58 facts,
a 68 KB PDF starting `%PDF`, a CSV with the header and no HTML entities.

## What a person can do now

| Capability | Route | Who |
|---|---|---|
| Download the report as a PDF | `GET /api/reports/pdf` | every member role |
| Download the same facts as a CSV | `GET /api/reports/csv` | every member role |

## The shape, and why it survived review

```
route → session → role → build_dashboard (fatal) → count + two date reads (degrade)
      → compose (pure) ──┬── render_pdf → BytesIO → response
                         └── render_csv → yielded rows
```

One composed fact list per section, two renderers, neither derived from the other. The
reviewer tried to break the "same facts" claim and could not, because there is nothing for
the two formats to disagree about.

## Decisions this build made, with the reason

| Decision | Why |
|---|---|
| Two renderers, one fact list | AC2.4.2 stops being a counting test and becomes true by construction |
| `html.escape` at the `Paragraph` boundary, never on the shared fact | reportlab parses XML: `<support@example.com>` vanishes and `<b>unclosed` raises. Escaping the shared value would put `&amp;` in the CSV |
| `neutralise_for_export` only for `str` values in the CSV | It stringifies; a delta of −12.5 would become `'-12.5`, turning a number into text |
| A failing metadata read degrades, a failing dashboard read is fatal | A report that refuses to exist because a count failed is worse than one that says the count could not be read |
| The PDF is composed before the response; the CSV streams | A `500` mid-PDF is impossible; a truncated CSV cannot become a `500`, so it is logged as `reason=stream` |
| Three fields added to U1's read | The report needs the run window and the predecessor; re-deriving BR5.5 here would be a second definition of "the last run" |

## What the tests prove

48 new tests across four files. Compose: six sections in order, the per-file row's three
facts, `n/a` versus a real `0.0%`, the three trend sentences, the recommendation's theme
title joined from the complaint view, ordering by absolute change, precision, and the
derivation constants naming `metrics.py`. Renderers: `%PDF`, the two hostile titles, the
escaped composer string, a `Paragraph` in every long cell, the CSV header and BOM, one row
per fact, a negative number left as a number, a formula theme neutralised, no entity
anywhere, `no_data` for an empty section, and more than one chunk. Route: 401, 422, 409,
the degraded 200, the 503 for the fatal read, both happy paths, `nosniff`/`no-store`, the
filename pattern, one count read with `limit(1)`, and no unbounded `feedback_records` read.

## Not proven, named

- **The end-to-end p95 (NFR12.1)** — no deployed timing harness. The render is 68 KB and
  well under a second locally.
- **PDF text extraction (NFR12.11)** — would need `pypdf`, which this Unit will not add to
  runtime requirements. What is asserted is the 200 and the escaped composer strings.
- **The theme ceiling (NFR12.26)** — a 5,000-theme run is slow and large by design; no
  top-N cut is allowed (FR4.6).
- **The whole-repository coverage floor** — still unmet for the same reason as U1–U3: the
  frontend has no test runner. Backend coverage is 94.83%.
