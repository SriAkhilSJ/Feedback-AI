# Scalability Design — u4-reports

**Upstream:** `../nfr-requirements/scalability-requirements.md` (NFR12.24–12.29),
`../functional-design/functional-spec.md` (How the PDF is built, open question 1),
`../functional-design/rules.md` (BR11.9), `inception/requirements-analysis/requirements.md`
(FR4.6), `aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/technology-stack.md`.

## What the document's size is a function of

| Input | Grows the document? | Why |
|---|---|---|
| Record count | **No** | a record's text never becomes a fact (BR11.5) |
| Theme count | **Yes**, linearly | one fact per theme per polarity |
| Recommendation count | Yes | one per complaint theme |
| Trend count | Yes | one per changed theme |
| Workspace name, run id | No | one fact each |

So the scaling question is "how many themes does a run produce", and the answer is bounded
by how many distinct things customers said — not by how many customers said them. A
50,000-record run with 40 themes is the same document as a 50-record run with 40 themes.

## The one unbounded thing, named

The theme table has no top-N cut (FR4.6, BR11.9). If a run produces 5,000 themes, the PDF is
a few hundred pages and the render is slow. The mitigation, if a measurement ever shows it:

```python
# The row source becomes a generator that materialises one theme row at a time.
# Flowable count stays constant; the document's page count still grows.
table = Table(_theme_rows(iter(themes)), ...)   # instead of a fully built list
```

It is mechanical and it is not built. Building it now would be a fix for a measurement
nobody has taken, and it changes nothing about the product.

## The reads stay constant-size

Three reads, at any workspace size:

| Read | Shape | Cost |
|---|---|---|
| the count | `count="exact"`, `limit(1)` | one index entry, no row body |
| earliest date | `order("submitted_at").limit(1)` | one row |
| latest date | `order("submitted_at", desc=True).limit(1)` | one row |

The failure this design prevents is specific and already seen in this codebase: a bare
select of `feedback_records` is capped by PostgREST's project row limit, so "records in this
workspace" would shrink as the workspace grows, and the report would disagree with the
records export about the same workspace.

## Concurrency

No lock, no queue, no job. Two people downloading is two renders on one Uvicorn worker; the
cost is CPU, not correctness, and there is nothing shared to contend on. A per-workspace
render lock would turn a read into a contended resource and add a stale-lock failure mode
that would then need its own recovery design.

## What this design does not do

- **No pagination of the report.** A report is one document; splitting it would be a
  different product.
- **No background job.** There is no queue in the stack, and a render on the request's own
  thread is already bounded by NFR12.1.
- **No stored export for reuse.** The invalidation problem would be larger than the render.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.24 | NFR-SC1 |
| NFR12.25 | NFR-SC2 |
| NFR12.26 | NFR-SC3 |
| NFR12.27 | NFR-SC4 |
| NFR12.28 | NFR-SC5 |
| NFR12.29 | NFR-SC6 |
