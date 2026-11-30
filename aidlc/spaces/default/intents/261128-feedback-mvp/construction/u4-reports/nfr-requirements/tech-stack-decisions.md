# Tech Stack Decisions — u4-reports

**Upstream:** `functional-design/functional-spec.md` ("How the PDF is built"),
`inception/contract-design/contract-summary.md` (C4),
`aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/technology-stack.md`,
`aidlc/spaces/default/memory/team.md` (Code Style, Deployment).

| ID | Decision | Choice | Alternatives rejected | Why |
|---|---|---|---|---|
| TS-U4-1 | How the PDF is produced | `reportlab` (already `reportlab>=4.1.0` in `backend/requirements.txt`): `SimpleDocTemplate` with a `BytesIO` buffer, one `Table` per section plus `Paragraph`s | A headless browser (Chromium in the image, ~300 MB and a process per render); `weasyprint` (needs cairo/pango, a native toolchain on the free instance); an external rendering API (a network hop and a cost for a document composed from data already in memory) | Pure Python, installs from a wheel, needs no system package, and its `Vera` faces ship inside the package so no font is committed or downloaded |
| TS-U4-2 | How customer text reaches the PDF | Every string passed through one escaper (`&`, `<`, `>`) at the point of printing; markup is never interpreted | Trusting `Paragraph` with raw text (measured: `<support@example.com>` vanishes, `<b>unclosed` raises); stripping angle brackets (silently alters what a customer's theme says) | The library parses XML; the only honest answers are "escape it" or "change the text", and one of those loses data |
| TS-U4-3 | How the CSV is written | The standard `csv` module over a generator, `utf-8-sig` (BOM), CRLF, `QUOTE_MINIMAL` | Building the string first (doubles memory, NFR12.4); a hand-rolled writer (quoting bugs) | U3 made the same decision for the records export, so both files open the same way in Excel |
| TS-U4-4 | How the two formats share content | One composed fact list per section; the PDF renderer and the CSV writer both consume it; neither derives from the other | Two composition paths (they drift, AC2.4.2 becomes unprovable); the CSV derived from the PDF's flowables (fragile, and couples the file to a library's internals) | "The CSV carries the same facts" is then true by construction, not by test |
| TS-U4-5 | Where formula neutralisation lives | `app/core/csv_safety.neutralise_for_export`, imported — not copied | A second implementation here | U3 moved it to `core` precisely so the two CSVs share one definition (NFR-S6 there) |
| TS-U4-6 | How the route is shaped | One route, `GET /api/reports/{format}`, `format` a `Literal["pdf", "csv"]` path parameter | Two literal routes (`/pdf`, `/csv`) | C4 documents a `422` for a format outside the set; two literal paths would make the same request a router `404`, which is a different error with a different message |
| TS-U4-7 | Dependencies added | **None.** `reportlab` is already pinned; `csv`, `io`, `html`, `datetime` are stdlib | Adding a PDF utility library for a six-section document | Every added dependency is a supply-chain and build-time cost for something six tables and a `Paragraph` already do |
| TS-U4-8 | The metadata reads | `core/scope.py`'s `count=` passthrough (U3 added it), plus two `order(...).limit(1)` reads | One unbounded select (PostgREST caps it — NFR12.3); computing the range in Python from fetched rows (the same cap) | The count is an index read with no row body, and the dates are two single-row index reads |
| TS-U4-9 | Where the derivation sentences live | Constants in this Unit's composer, each quoting `metrics.py` by name, with a test that fails when the formula changes | Asking U1 to add a `basis` field to C7 | The payload has no `basis`; adding one is an additive contract change U1 would have to own for a sentence only this document prints |
| TS-U4-10 | Configuration surface | None added. `THEME_MIN_MENTIONS` is read from the existing settings and printed in the empty-case sentence | A report-specific threshold | The report must use the dashboard's threshold, or the screen and the paper would disagree about the same run |

## What this Unit deliberately does not add

- **No PDF template engine.** Six sections with known column widths do not need one.
- **No font file in the repository.** `Vera` ships inside `reportlab`; a committed font is a
  licence question and a binary in a git history.
- **No stored artefact and no job** — the reason is in `reliability-requirements.md`
  (NFR12.20), and it is a reliability decision, not a performance one.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.36 | TS-U4-1 |
| NFR12.37 | TS-U4-2 |
| NFR12.38 | TS-U4-3 |
| NFR12.39 | TS-U4-4 |
| NFR12.40 | TS-U4-5 |
| NFR12.41 | TS-U4-6 |
| NFR12.42 | TS-U4-7 |
| NFR12.43 | TS-U4-8 |
| NFR12.44 | TS-U4-9 |
| NFR12.45 | TS-U4-10 |

## Sources

- `reportlab>=4.1.0` and its bundled `Vera` faces, verified in the installed package.
- `backend/app/core/csv_safety.py` and `backend/app/core/scope.py` (both U3's).
- C4's route shape and its `422` from `contract-summary.md`.
- The `Vera`/`U+FFFD` reasoning and the XML-parsing measurement from the functional design.
