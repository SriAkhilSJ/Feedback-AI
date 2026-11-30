# Performance Requirements — u4-reports

**Upstream:** `functional-design/functional-spec.md` (WF10, WF11, "How the PDF is built"),
`functional-design/rules.md` (BR11.4, BR11.9, BR11.15), `inception/requirements-analysis/requirements.md`
(FR6.1, FR6.2, NFR3, NFR6), `inception/contract-design/contract-summary.md` (C4, C7),
`aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/technology-stack.md`,
`aidlc/spaces/default/memory/team.md` (Deployment > Runtime limits we design for).

Two numbers decide whether this Unit is usable: how long a download takes, and how much of a
512 MB process it holds while it takes it. Both are bounded by the **aggregate** shape the
functional design already chose — the document prints themes, recommendations, trends and
figures, never a record's text — so the cost follows the theme count, not the record count.

| ID | Requirement | Target | Why this number | How it is measured |
|---|---|---|---|---|
| NFR12.1 | The PDF is composed in the request and sent once, never stored | End-to-end p95 ≤ 10 s for a run over 1,500 records. The PDF is fully composed before the response starts; the CSV begins streaming as it writes | The dashboard read this Unit calls is one of U1's already-budgeted reads; the render is CPU on materialised facts, measured at ~6.8 MB and well under a second for a 500-theme document. 10 s is a *target for this document*, not an inheritance from the screen's PR-7, which budgets a different call. A 60 s client timeout (D2) covers the free instance's ~30 s cold start | **Deferred at the wall clock, asserted in shape**: a CI test with a 1,500-record fixture asserts one dashboard read, three bounded metadata reads, one render, and no write; the timing is measured on a deployed instance when one exists |
| NFR12.2 | Resident memory while rendering is bounded by the theme count, not the record count | ≤ 64 MB peak for a run with ≤ 500 themes at 1,500 records; the same document at 50 records costs the same | `reportlab` holds flowables per row; the fact list is O(themes + recommendations + trends). A 4× margin over a realistic 500-theme document keeps the assertion honest without pinning a library's internals | A `tracemalloc` test: compose + render a 500-theme, 200-recommendation, 200-trend fixture and assert peak < 64 MB. A second run at 50 records asserts the difference is under 8 MB, which is the "constant in the record count" claim |
| NFR12.3 | The three bounded metadata reads are cheap and cannot be capped by the project's row limit | One `count=exact` read with `limit(1)`; two `order(submitted_at).limit(1)` reads; ≤ 150 ms p95 warm, zero full-table fetches | A bare select is bounded by PostgREST's project-level row cap, which is exactly how a report disagrees with the records export. The count reads no body; the two date reads are single index rows | Asserted in shape in CI with a recording double: exactly one count read, exactly two one-row reads, and **no read of `feedback_records` without a `limit`**. Latency deferred with NFR12.1 |
| NFR12.4 | The CSV is written row by row, not assembled | ≤ 32 MB peak for the same fixture; one row in memory at a time | The CSV is the same facts in a flat shape; buffering it in a `StringIO` first would double the memory for no benefit, and a spreadsheet of 200 themes is small enough that streaming is nearly free | A `tracemalloc` test over the same fixture, asserting peak < 32 MB and that the writer yields more than one chunk |
| NFR12.5 | Composition cost is small next to the render | ≤ 50 ms to turn a 500-theme dashboard payload into facts | The render dominates; 50 ms is ~10× the realistic cost | A wall-clock assertion with **no self-calibration**: the benchmark reports the number and fails above 200 ms, which is a fixed budget rather than a multiple of whatever the machine did last time. A median-relative guard on a CI machine with no stored baseline is a guard that passes after a 5× regression |
| NFR12.6 | A cold instance does not look hung | The client waits 60 s (D2); the server adds no retry and no background job; nothing in this Unit sleeps | The free instance sleeps after 15 minutes and takes ~30 s to wake. A report page that retries would turn one wake into three | Asserted structurally: no `sleep`, no retry loop and no thread in the module; the 60 s value is asserted in U5's client configuration, named here so it is not lost |

## The two shapes that protect the numbers

| Property | What it protects | Where it is stated |
|---|---|---|
| Aggregate-only facts | memory (NFR12.2) and latency (NFR12.1) — the document is the same size for 50 records and 5,000 | `functional-spec.md` > How the PDF is built; BR11.5 |
| Bounded metadata reads | correctness and the row cap (NFR12.3) — the reported record count cannot be short | `functional-spec.md` > WF10 step 4 |

## What is deliberately not a performance requirement

- **The report's own size ceiling.** There is none, and that is deliberate: FR4.6 forbids a
  top-N cut, and a report that truncates its own theme list to stay small is a report that
  lies about what customers said. The risk is named, and the mitigation if a measurement
  ever shows it is mechanical (an on-demand row source), recorded as `NFR12.2`'s ceiling
  rather than pretended away.
- **Concurrency of downloads.** No lock, no queue: two people downloading is two renders on
  one worker. The cost is CPU, not correctness, and the free instance serves a handful of
  users.
- **Cold start.** The platform's ~30 s, not this code's; excluded from NFR12.1's measure the
  same way NFR3 excludes it from the dashboard's.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.1 | NFR-P1 |
| NFR12.2 | NFR-P2 |
| NFR12.3 | NFR-P3 |
| NFR12.4 | NFR-P4 |
| NFR12.5 | NFR-P5 |
| NFR12.6 | NFR-P6 |

## Sources

- PR-7's 10 s at 1,500 records from `inception/contract-design/contract-summary.md` and U1's
  NFR requirements, cited so this Unit does not quietly invent a looser target.
- The 512 MB / one-worker / 15-minute-sleep topology from `aidlc/spaces/default/memory/team.md`.
- `reportlab>=4.1.0` in `backend/requirements.txt`; `metrics.py`'s rounding, which fixes the
  figures' precision before this Unit sees them.
- The PostgREST row-cap hazard and the `count=exact` shape from
  `backend/app/services/records_export.py`.
