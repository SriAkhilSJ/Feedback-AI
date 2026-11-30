# Entities — u4-reports

**Stage:** Functional Design · **Unit:** U4 `u4-reports` · **Date:** 2026-11-29
**Upstream:** `inception/units-generation/unit-of-work.md` (the U4 definition, its boundaries and its two constraints), `inception/domain-design/components.md` (ReportingExport; the `Report` entity it declares), `inception/requirements-analysis/requirements.md` (FR6.1–FR6.3, FR7.1–FR7.2), `inception/user-stories/stories.md` (US1.5, US1.6, US2.4, US4.2, US4.3), `inception/contract-design/contract-summary.md` (C4, C7), `construction/u1-walking-slice/functional-design/entities.md` and `construction/u3-team-and-data/functional-design/entities.md` (the entities this Unit reads and the one document it must stay distinguishable from)

Every entity here is **computed inside one request**. This Unit writes no row, adds no
table, and stores no document: `components.md` declares a `Report` entity, and this
design explains why v1 does not need it to exist as a table (see "The `Report` entity,
and why it is not a table"). A `ReportDocument` is derived from the run it names, so
re-deriving it is always cheaper and never staler than keeping a copy.

## ReportDocument — the document, never stored

The thing a download returns. Its identity is `(workspace, runId, format)`: the same
three facts that decide its content, which is why nothing has to be persisted to know
which document a file is.

| Attribute | Type | Source | Notes |
|---|---|---|---|
| `documentType` | string | constant | always `report`; the CSV's first row and the PDF's title both carry it |
| `format` | string | the route path | `pdf` or `csv`, nothing else |
| `runId` | string | C7 `Insight.dashboard` | the run the document reflects, printed in section 1 |
| `generatedAt` | timestamp | the request clock, UTC | when the bytes were produced, not when the run happened |
| `filename` | `ReportFilename` | derived | see below |
| `mediaType` | string | the format | `application/pdf` or `text/csv; charset=utf-8` |
| `sections` | `ReportSection[6]` | composed | always six, always in the fixed order |

**Invariant.** The document is a pure function of one resolved run: the same run and the
same format always produce the same six sections and the same facts, so a stored copy
could only ever be a staler version of the same thing. Nothing in it is read twice, and
nothing in it is written anywhere.

## ReportSection — one of the six, always present

| Attribute | Type | Notes |
|---|---|---|
| `key` | string | `summary`, `satisfaction`, `loved`, `complaints`, `recommendations`, `trends` |
| `order` | integer | 1–6, fixed |
| `title` | string | the printed heading, numbered: `1. Summary` … `6. Trends since the previous run` |
| `caption` | string | one line saying what the section contains and which run it comes from |
| `emptyCase` | string | **one constant sentence**, the same string in both documents |
| `facts` | `ReportFact[]` | empty exactly when `emptyCase` is printed |

**Invariant.** All six sections exist in every document. A section with no facts prints
its `emptyCase` sentence instead of disappearing, so "nothing qualified" and "this
product forgot the section" can never look alike. The sentence is one constant per
section rather than a sentence written by each renderer, which is what makes the PDF and
the CSV agree on their empty cases as well as on their numbers.

## ReportFact — the one unit both documents carry

The fact is the model; the PDF renders it as a table cell or a key/value row, and the CSV
writes it as one line. One fact model is what makes "the same data" (FR6.2) checkable
instead of asserted.

| Attribute | Type | CSV column | PDF rendering | Rule |
|---|---|---|---|---|
| `section` | string | `section` | the section it sits in | one of the six keys |
| `item` | string | `item` | not printed | a stable machine key: `run_id`, `csat`, `theme`, `recommendation`, `trend`, `no_data`, `file_outcome` … |
| `rank` | integer \| null | `rank` | the leading number | set only in sections 3–6; null in 1–2 |
| `label` | string | `label` | the row's name cell | the human-facing name, including the sentiment-derived parenthesis where the fact is a proxy |
| `value` | string \| number \| null | `value` | the value cell | a number stays a number; `null` becomes the not-applicable sentence (BR11.7) |
| `unit` | string \| null | `unit` | part of the value cell | `%`, `score`, `count`, `percent_change`, `outcome`, `id`, `timestamp`, or null |
| `note` | string \| null | `note` | a second line under the value, or a footnote | the evidence, the basis, or the empty-case sentence |

**Invariant.** Every fact the PDF prints is exactly one CSV row and every CSV row is a
fact the PDF prints — the CSV is not a superset and the PDF is not a summary. A fact is
therefore never created by a renderer: both renderers receive the same list.

## SatisfactionFigure — a measurement, or the absence of one

| Attribute | Type | Notes |
|---|---|---|
| `key` | string | `csat`, `nps`, `sentiment`, `positive`, `neutral`, `negative`, `records` |
| `value` | number \| null | from C7 `metrics`; U1 computes it, this Unit never does |
| `unit` | string | `%` for CSAT, `score` for NPS and the sentiment mean, `count` for the rest |
| `isProxy` | boolean | CSAT and NPS come from `csatIsProxy`/`npsIsProxy` in the payload, never from a constant here |
| `label` | string | `CSAT (sentiment-derived proxy)` when `isProxy`, plain otherwise |
| `basis` | string | the derivation this Unit owns as a constant, quoting `metrics.py` by name (C7 carries no `basis` field), printed so a reader knows what the number means |

**Invariant.** A `null` value prints "n/a — no analysed records" and a real `0` prints
`0`. The two are never both rendered as `0`, and a proxy label is driven by the payload's
own flag so the claim cannot outlive the fact that made it true.

## ReportRunFacts — the resolved run, read once

| Attribute | Type | Source | Notes |
|---|---|---|---|
| `runId` | string | C7 | the run every figure belongs to |
| `startedAt`, `finishedAt` | timestamp | C7 (dependency `D1`) | the window in which the run read and analysed |
| `counts` | map | C7 `counts` | `filesRead`, `rowsImported`, `rowsSkipped`, `duplicatesSkipped` |
| `files` | list | C7 `files` | per-file `name`, `outcome`, `rowsImported`, `rowsSkipped` |
| `metrics` | `SatisfactionFigure[7]` | C7 `metrics` | section 2's content |
| `previousRunId` | string \| null \| absent | C7 (dependency `D1`) | three distinguishable states, and the third one means "this read does not say" |

**Invariant.** Resolved exactly once per request, from one call. No figure in the
document is re-read after composition starts, so a run that completes mid-download
cannot make section 1 and section 2 disagree. An **absent** `previousRunId` is never
read as `null`: absent means the read does not answer the question and the document says
nothing about a predecessor.

## ReportedPeriod — what period of feedback the document covers

| Attribute | Type | Source | Notes |
|---|---|---|---|
| `from`, `to` | date \| null | this Unit's own scoped read of `feedback_records.submitted_at` | earliest and latest submission dates present in the workspace |
| `workspaceRecords` | integer | the same read, counted | how many records exist in the workspace |
| `analysedRecords` | integer | C7 `metrics.records` | how many of them this run classified |

**Invariant.** The period is always labelled as the workspace's feedback dates, never as
"the period this run covers" or "the reporting period". A report that said "CSAT 62% for
March" because March happened to contain the run would be inventing a claim the data does
not make; the run's own window is printed separately, as the window in which the figures
were computed.

## ReportFilename — the document's name

```
<workspace-slug>-report-<run8>-<YYYY-MM-DD>.<pdf|csv>
acme-retail-report-3f9a2c1d-2026-11-29.pdf
```

| Part | Rule |
|---|---|
| `<workspace-slug>` | the workspace's slug, unchanged; it already carries the 16-hex suffix U1 generates |
| `report` | the literal word `report`; the records export uses `records` and the two are never swapped |
| `<run8>` | the first eight hex characters of `runId`, so two documents from two runs differ in the name |
| `<date>` | the generation date, UTC |
| extension | `.pdf` or `.csv`, matching the requested format |

**Invariant.** A report filename always contains `report-` and a run fragment; a records
filename always contains `records` and no run fragment. Neither is ever a prefix of the
other, so a person holding both files, or a script sorting a download folder, can tell
them apart without opening anything.

## Relationships

```mermaid
flowchart LR
    WS["Workspace"] --> RUN["Last completed ImportRun"]
    RUN --> READ["C7 dashboard read: counts, metrics, views, recommendations, trends"]
    WS --> PERIOD["ReportedPeriod: submission dates and record count"]
    READ --> DOC["ReportDocument"]
    PERIOD --> DOC
    DOC --> SECTIONS["Six ReportSections in fixed order"]
    SECTIONS --> FACTS["ReportFacts"]
    FACTS --> PDF["PDF renderer"]
    FACTS --> CSV["CSV writer"]
```

Text fallback: the workspace owns the run; the last completed run is read once through
C7, which returns the counts, the three figures and their counts, both ranked views, the
recommendations and the trend points. A second small scoped read supplies the submission
date range and the workspace's record count. Both feed one `ReportDocument` of six
sections, each holding `ReportFact`s, which the PDF renderer and the CSV writer consume
identically. No arrow points back into storage: nothing here writes.

## The `Report` entity, and why it is not a table

`components.md` declares `Report { reportId, format, generatedAt, runId }` and C6 lists
`Report` among the rows a workspace deletion cascades. This design **does not create that
table**, and the reason is that every one of those four attributes is either derived or
already stored:

| Attribute | Where it actually lives |
|---|---|
| `reportId` | derived: `(workspace, run8, format)` names the document exactly |
| `format` | the request |
| `generatedAt` | printed in the document and stamped in its filename |
| `runId` | `import_runs.id` |

A row would hold nothing that is not already recoverable, would be written on every
download, and — this is the part that decides it — would put a second write and a second
failure mode inside the one request whose whole job is to hand back a correct file. So:

- **FR7.2 is satisfied vacuously for this Unit.** Deleting a workspace removes its
  feedback records, issues and recommendations (U3's cascade); it removes no report,
  because no report is stored. That is stated here rather than left for a reader to
  notice, and `traceability.json` marks FR7.2 `N/A` with U3 as its owner.
- **C6's `Report` cascade stays declared.** If a stored artefact is ever wanted — an
  emailed report, a "last generated" line on a screen — it arrives as a new table with a
  foreign key to `workspaces`, which cascades exactly as the other eight do. The contract
  needs no change to allow that; it is an additive change under C4's own rules.
- **The deployment note U3 already made applies here too.** The schema is applied by hand
  in the SQL editor, so every table avoided is a manual step avoided on the day of the
  deadline.

## What this Unit deliberately does not create

- **A theme, a recommendation or a trend.** It reads all three (BR11.4). Computing any of
  them here would create a second definition of a rule U1 owns, and the report would then
  be free to disagree with the dashboard.
- **A per-record document.** The records CSV is U3's, with its eight columns and its
  owner-or-admin rule. This Unit's CSV is the report in another format, and BR11.10 draws
  the line between them.
- **A cache.** U1's tech-stack decisions already rejected caching the PDF per run
  ("a second artefact to invalidate"), and an arithmetic argument for re-rendering is in
  `functional-spec.md`.
- **An audit log of downloads.** Nothing in FR6 or FR7 asks who downloaded what, and a
  log row is exactly the write this Unit's design otherwise does not need.
