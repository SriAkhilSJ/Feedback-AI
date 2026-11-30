# Reliability Design — u4-reports

**Upstream:** `../nfr-requirements/reliability-requirements.md` (NFR12.16–12.23),
`../functional-design/functional-spec.md` (WF10, WF11, failure paths),
`../functional-design/rules.md` (BR11.2, BR11.3, BR11.7, BR11.12, BR11.14),
`inception/contract-design/contract-summary.md` (C7),
`aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/technology-stack.md`.

## One read decides the document, and its absence decides the refusal

```python
dashboard = build_dashboard(db, session, settings)     # the only fatal read
if dashboard["runId"] is None:
    raise conflict("This workspace has no completed analysis yet. …")
```

**The dependency this exposes, stated rather than assumed.** BR11.12's three trend branches
and section 1's run window need three fields the dashboard read does not return:
`startedAt`, `finishedAt` and `previousRunId` (functional design D1 / C7's additive
amendment). C7 rule 3 makes them safe to add, U1's route is in this repository, and this
Unit's code generation adds them to `build_dashboard` as its first step — a scoped read of
the run row and of its predecessor, in U1, traced as D1. **Until that lands, the document
prints the D1-absent sentence** ("No trend change to report.") rather than inventing a
comparison, which is why the fallback branch exists at all.

The status and the content come from the same value, so a document can never name run A
while printing run B's figures. There is no second derivation of "the last run" in this
Unit; BR5.8's rule lives in U1's read and is inherited, not re-implemented.

## Failure classification, by what it costs the document

| What failed | Answer | Why |
|---|---|---|
| `build_dashboard` (the run, its figures) | `503 database_unavailable` | there is no document without it |
| the count read, or either date read | `200`, the section prints `n/a — … could not be read` | the document is still true; refusing it would be worse for the person |
| composition or render | `500 report_render_failed`, nothing sent | a broken report is never a short one |
| PDF composition mid-flight | impossible: the PDF is fully composed before the response starts | |
| CSV generation mid-flight | the stream closes; `outcome=failed reason=stream`; the browser shows a failed download | the status is already 200 and cannot be changed |

That last row is the honest one. It is not a defect to be hidden; it is a limitation of
streaming, named so an operator reading `reason=stream` knows the person did not get a file.

## Absence, in three shapes

| State | What is printed | What it must never be |
|---|---|---|
| a figure with no measurement | `n/a — no analysed records` | `0`, `0.0`, or an empty cell |
| a genuinely zero figure (neutral-only run) | `0.0%` — a measurement | mistaken for the row above |
| no theme above threshold | "No loved theme met the reporting threshold of {THEME_MIN_MENTIONS} mentions in this run." | an empty table |
| first completed run | "This is the first completed run, so there is nothing to compare." | "No trend change to report." |
| a predecessor with no movements | "No theme changed frequency against the previous run." | the first-run sentence |
| no predecessor field at all (D1 absent) | "No trend change to report." | a claim about a run that was never compared |
The last three are one rule (BR11.12) with three branches, and each branch is a test.

## Nothing persists

The document is a pure function of `(workspace, run, format)`. No `reports` table, no
stored file, no cache, no job, no audit row. A restart mid-download loses a render; the next
download recomposes it from the same three inputs and produces the same facts.

That is also why there is nothing to invalidate when a new run completes: the next download
resolves the new run and prints it. A stored artefact would be the only thing that could go
stale.

## Determinism

Two composes from the same `(workspace, run)` produce equal fact lists — same order, same
precision, same labels — because the composer sorts nothing the read already ordered and
formats every figure through one function. The PDF's bytes differ only in the stamped
generation time, which is itself a fact.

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
