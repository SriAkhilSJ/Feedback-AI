# Logical Components — u4-reports

**Upstream:** `../functional-design/functional-spec.md` (the six sections, WF10, WF11),
`../functional-design/entities.md` (ReportRunFacts, ReportFact, ReportSection),
`../nfr-requirements/tech-stack-decisions.md` (TS-U4-1 to TS-U4-10),
`inception/domain-design/components.md` (ReportingExport),
`inception/contract-design/contract-summary.md` (C4, C7).

One component, six collaborators it does not own. The report is a **renderer**, and the
component diagram is the argument for that.

```
        ┌──────────────────────────── reports (this Unit) ───────────────────────────┐
        │                                                                            │
  HTTP  │  routes/reports.py ── resolve_session ── assert_role ── format ── respond   │
        │         │                                                                  │
        │         ▼                                                                  │
        │  services/reports/compose.py  ──►  ReportRunFacts (+facts per section)      │
        │         │  reads: count, two dates (scope.py)                              │
        │         ├──────────────►  render_pdf.py   ── escape ── Paragraph ─► BytesIO│
        │         └──────────────►  render_csv.py   ── neutralise ── csv.writer ─► ↑ │
        └────────────┬───────────────────────────────────────────────────────────────┘
                     │ consumes (does not own)
                     ▼
   U1: build_dashboard / last_completed_run / THEME_MIN_MENTIONS
   U3: core/scope.py (count=), core/csv_safety.py, services/records_export.filename_for
```

## Modules, and why the split is where it is

| Module | Responsibility | Why it is separate |
|---|---|---|
| `routes/reports.py` | session, role, format, headers, the outcome log line | a route that composes is a route that cannot be tested without HTTP |
| `services/reports/compose.py` | turn the dashboard payload into facts; choose the empty case; precision; the three `n/a` shapes | pure: no I/O, no library, testable with a dict. An unavailable figure is a fact whose `value` is `None` and whose rendering is `n/a` — the fact state exists in the model, so the `degraded` path needs no new type |
| `services/reports/render_pdf.py` | reportlab: styles, tables, the escaper, the glyph counter | the only module that imports reportlab |
| `services/reports/render_csv.py` | rows, BOM, CRLF, the neutraliser | the only module that writes a CSV |
| `services/reports/facts.py` | the dataclasses (`ReportRunFacts`, `ReportFact`, `ReportSection`) | the shared vocabulary both renderers read |

**The seam that matters:** `compose` returns facts; the two renderers consume them and
nothing else. That is what makes "the CSV carries the same facts" true by construction
rather than by a test that counts lines, and it is why neither renderer may call the other.

## What each collaborator supplies, and what happens when it does not

| From | What | If absent |
|---|---|---|
| U1 `build_dashboard` | the run, its figures, the three arrays | `503` — there is no document |
| U1 `last_completed_run` | (inside `build_dashboard`) the run row | `409` when `runId is None` |
| U1 `settings.THEME_MIN_MENTIONS` | the threshold printed in the empty sentences | a setting, not a call: it cannot be absent |
| U3 `core/scope.py` | the count shape and the two date reads | `n/a` for that figure, `200` |
| U3 `core/csv_safety.py` | `neutralise_for_export` | import error at startup, not a runtime surprise |
| U3 `services/records_export.filename_for` | the sanitiser pattern the report filename reuses (`re.sub("[^a-z0-9-]", "", slug)`) | the filename falls back to `workspace` |

## What this component deliberately is not

- **Not an analyser.** No theme, rank, threshold, figure, recommendation or trend is
  computed here (BR11.9). The one thing it does compute is formatting.
- **Not a store.** It writes nothing, anywhere (NFR12.20).
- **Not a second API for the same data.** U3's records export is a different document for a
  different reader; this Unit neither calls it nor re-specifies its columns.

## The tests this split makes possible

| Test | What it needs |
|---|---|
| compose → facts | a dict payload, no database, no HTTP |
| render PDF → bytes | facts, no database |
| render CSV → rows | facts, no database |
| the route's refusals | a session double and a recording query double |
| one fact list, two formats | compose once, render both, compare |

That is the point of the seam: four of the five rows need no database and no HTTP, so the suite
runs in seconds and a failure names the module.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.1 | NFR-P1 |
| NFR12.7 | NFR-S1 |
| NFR12.16 | NFR-RL1 |
| NFR12.30 | NFR-O1 |
| NFR12.39 | TS-U4-4 |
