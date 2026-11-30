# Reliability Requirements — u4-reports

**Upstream:** `functional-design/functional-spec.md` (WF10, WF11, failure paths),
`functional-design/rules.md` (BR11.2, BR11.3, BR11.7, BR11.12, BR11.14),
`inception/requirements-analysis/requirements.md` (FR6.1, NFR6, NFR9),
`inception/contract-design/contract-summary.md` (C4, C7).

A report is a document somebody will quote. The reliability question is therefore not
"does it stay up" but **"can it ever say something that is not true"** — a zero where there
was no measurement, a comparison against a run that does not exist, a half-written file, a
figure that disagrees with the screen.

| ID | Requirement | Target | Why | Verified by |
|---|---|---|---|---|
| NFR12.16 | Both formats reflect the last completed run, resolved once | One `build_dashboard` call per request; `runId: None` is the only thing that decides the `409`, so status and content cannot disagree | Two derivations of "the last run" is how a PDF names run A while its figures come from run B | A test that runs the composer twice with a run completing in between and asserts each document names its own run; and a test that a `None` run id yields `409` with no document |
| NFR12.17 | Absence is never rendered as a measurement | A null figure prints `n/a`; no figure prints `0`, `0.0` or an empty cell in place of "not measured" | "CSAT 0%" is a business claim; "no analysed records" is a fact. The two must never be confused, in either format | **Two** payloads, because only two are reachable: all-null metrics (a run whose analysis produced no scores) and a neutral-only run, whose CSAT is genuinely `0.0%` and must print as a measurement. A run with zero analysed records is not reachable through the route — `runs.py` sends it to `completed_no_usable_records`, which `last_completed_run` does not serve, so that workspace gets BR11.2's `409`. The empty-case sentences are still asserted at the composer, where that state can be constructed directly |
| NFR12.18 | The three empty cases of section 6 are distinguishable | `previousRunId` absent → "No trend change to report."; explicitly null → "This is the first completed run…"; a run id with no points → "No theme changed frequency…" | "We did not compare" and "nothing changed" are different findings, and conflating them is the most common lie a trend section tells | Three tests, one per branch, asserting the exact sentence |
| NFR12.19 | The PDF is composed **entirely before the response starts**, so a failure is a clean `500` with no body; the CSV streams, so its only mid-flight failure is a truncated download, and that is logged rather than hidden | PDF: composition raises before `StreamingResponse` exists → `500 report_render_failed`, no bytes sent. CSV: a failure after the first chunk cannot be a `500` — the status is already 200 — so it closes the stream, logs `outcome=failed reason=stream`, and the browser shows a failed download. Neither format ever answers 200 with an empty body | A truncated PDF opens in some readers and not others, which is worse than a clean failure; a buffered CSV would make the failure clean but double the memory NFR12.4 forbids | PDF: a renderer that raises mid-composition → `500`, the named code, `Content-Length` absent. CSV: a generator that raises after two chunks → the test asserts the two chunks arrived **and** that `outcome=failed reason=stream` was logged — the honest assertion, because the status cannot be changed after the first byte |
| NFR12.20 | Nothing is persisted | No stored file, no `reports` table, no cache, no job, no download audit row; the only trace is one log line per outcome | The document is a pure function of `(workspace, run, format)`; storing it creates an invalidation problem that does not otherwise exist | A source test that the module imports no writer, and a recording double asserting zero writes across a PDF and a CSV |
| NFR12.21 | A restart mid-download loses a render, not data | No state survives the request; the next download recomposes | The free instance restarts without warning; a cached artefact would be the thing that breaks | Asserted structurally (NFR12.20's test covers it) |
| NFR12.22 | A failure is classified by **what it costs the document**: the dashboard read is fatal, a metadata read is not | The dashboard read (the run and its figures) raising → `503 database_unavailable`, because there is no document without it. Either metadata read (the record count, the two dates) raising → the section prints its `n/a` sentence (WF10 step 4) and the document is still produced with `200` — a report that refuses to exist because a count failed is worse than a report that says the count could not be read. A composition or render failure → `500 report_render_failed` | A `500` tells the caller their request was wrong; it was not. But a `503` for a decorative count turns a degraded document into no document, which is the opposite of what a person needs when the database is having a bad minute | Three tests: a failing `build_dashboard` → `503`; a failing count read → `200` with `n/a — the workspace's record count could not be read`; a raising renderer → `500` |
| NFR12.23 | The document never changes between two reads of the same run | The same `(workspace, run)` yields byte-identical facts (ordering, precision, labels) — the PDF's bytes may differ by creation date, which is itself a stamped fact | A report that reorders itself run to run is a report nobody can diff | Compose twice from the same fixture and assert the fact lists are equal, including order |

## What this Unit does not promise

- **A stored artefact.** There is none, so there is nothing to invalidate, nothing to clean
  up and nothing to serve stale. The cost is CPU per download, which NFR12.1 bounds.
- **A retry.** The client may retry; the server does not, because a retry on a slow render
  multiplies the CPU on a single worker rather than helping.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.16 | NFR-RL1 |
| NFR12.17 | NFR-RL2 |
| NFR12.18 | NFR-RL3 |
| NFR12.19 | NFR-RL4 |
| NFR12.20 | NFR-RL5 |
| NFR12.21 | NFR-RL6 |
| NFR12.22 | NFR-RL7 |
| NFR12.23 | NFR-RL8 |

## Sources

- BR11.2, BR11.3, BR11.7, BR11.12 and BR11.14 from `functional-design/rules.md`.
- `last_completed_run`'s single read and `metrics.py`'s nullable figures.
- NFR6 (failures visible) and NFR9 (`/health` proves something) from requirements.md.
- The `503`-versus-`500` distinction as U3's `delete_workspace` now implements it.
