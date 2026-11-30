# Performance Design — u4-reports

**Upstream:** `../nfr-requirements/performance-requirements.md` (NFR12.1–12.6),
`../functional-design/functional-spec.md` (WF10, WF11, How the PDF is built),
`../functional-design/rules.md` (BR11.4, BR11.9),
`inception/contract-design/contract-summary.md` (C4, C7),
`aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/technology-stack.md`.

## The shape, in one pass

```
GET /api/reports/{format}
  resolve_session            → 401/403            0 reads of workspace data
  assert_role(3 roles)       → 403
  format check               → 422 (a Literal path parameter: FastAPI refuses before the handler runs)
  build_dashboard            → 409 if runId is None      ← the only fatal read
  count + two date reads     → on failure: the section prints n/a, 200
  compose facts              ← pure, no I/O
  pdf: compose into BytesIO, then respond       csv: yield rows
```

Everything expensive happens **after** the run is resolved, so a request that will be
refused has paid nothing. Everything expensive happens **before** the response starts for
the PDF, so a failure is a `500` rather than a truncated file.

## Where the time goes

| Step | Cost | Bound | NFR |
|---|---|---|---|
| `build_dashboard` | U1's; ~1 query per array plus the run row | already budgeted for the screen | NFR12.1 |
| Count read | one `count=exact` with `limit(1)`; no row body | an index read on `(workspace_id, submitted_at)` | NFR12.3 |
| Two date reads | two `order(submitted_at).limit(1)` | one row each | NFR12.3 |
| Compose | pure Python over ~500 theme rows | ≤ 50 ms, asserted at a fixed 200 ms ceiling | NFR12.5 |
| Render (PDF) | reportlab flowables, one `Table` per section | ~1 s at 500 themes, measured | NFR12.1 |
| Render (CSV) | `csv.writer` over the fact list | negligible | NFR12.4 |

## Memory

The fact list is the only structure that grows, and it grows with themes, not records.
Measured on the installed reportlab: a 500-theme, 200-recommendation, 200-trend document
peaks at **~6.8 MB**, which is a 9× margin under NFR12.2's 64 MB. The PDF holds one `Table`
plus that section's `Paragraph`s at a time; the CSV holds one row.

What would break the bound, and is therefore refused: a fact carrying record text (BR11.5
forbids it), a theme table with an unbounded row source (NFR12.26 names the mitigation), or
buffering the CSV before sending (NFR12.4 forbids it).

## The two formats, deliberately asymmetric

| | PDF | CSV |
|---|---|---|
| When bytes start | after composition completes | as the first row is written |
| Failure mode | `500`, nothing sent | truncated download, `outcome=failed reason=stream` |
| Memory | facts + flowables | facts + one row |

That asymmetry is a decision, not an accident: a PDF that streams cannot be retried cleanly
by a browser, and a CSV that buffers to make its failures clean would double the memory for
no product gain.

## Measured, or not

| Claim | How |
|---|---|
| Composition ≤ 50 ms | asserted at a fixed 200 ms wall clock in CI; the number is reported |
| Peak memory | `tracemalloc` over a synthesised 500-theme payload |
| One count read, two one-row reads, no unbounded select | a recording double |
| p95 ≤ 10 s end to end | **deferred**: no deployed timing harness. The target exists so the ceiling has a stated cost |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.1 | NFR-P1 |
| NFR12.2 | NFR-P2 |
| NFR12.3 | NFR-P3 |
| NFR12.4 | NFR-P4 |
| NFR12.5 | NFR-P5 |
| NFR12.6 | NFR-P6 |
