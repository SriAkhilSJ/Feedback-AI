# Functional Specification — u4-reports

**Stage:** Functional Design · **Unit:** U4 `u4-reports` · **Date:** 2026-11-29
**Stories:** US2.4 (download the report), US1.5 and US1.6 (the walkthrough's download step), US4.2 and US4.3 (tenancy and visible failure on every surface, this one included)
**Upstream:** `inception/units-generation/unit-of-work.md` (the U4 definition), `inception/requirements-analysis/requirements.md` (FR6.1–FR6.3), `inception/user-stories/stories.md` (US2.4, AC2.4.1–AC2.4.3, AC1.5.2), `inception/contract-design/contract-summary.md` (C4 and C7, and C4's open point on typography), `inception/domain-design/components.md` (ReportingExport), `construction/u1-walking-slice/nfr-design/performance-design.md` (PR-7), `functional-design/entities.md`, `functional-design/rules.md`

Two routes, one document in two formats, six sections. Everything this Unit knows it
reads in one call; everything it produces it produces inside the request.

Three decisions shape the specification and are argued where they appear: the report
**renders** U1's dashboard read rather than recomputing anything (§ The six sections),
the PDF is **composed in the request and is aggregate-only** so its size does not follow
the record count (§ How the PDF is built), and the two documents are kept apart by
filename, header and content because two files called `…-csv` is how a product confuses
its users (§ Two documents, two names).

## Scope

| In | Out |
|---|---|
| `GET /api/reports/{format}` — one route, `format` an enum of `pdf` and `csv` (C4's shape, which is why an unknown value is the design's `422` rather than a router `404`) | The download buttons — U5 renders them (D3) |
| The six sections and their empty cases, in both formats | Computing a figure, a rank, a theme, a recommendation or a trend — U1's, rendered here |
| The sentiment-derived label in both documents | The dashboard's copy of the same label — U1 and U5 |
| Filename, headers, `no-store`, and the failure envelope | Any stored artefact, cache, job queue or download audit row |
| The role assertion that every member role reads reports | The per-record CSV export with its eight columns and its owner-or-admin rule — U3's |

## The six sections

FR6.1 names six sections. These are they, derived from what `build_dashboard` actually
returns and from the three facts it does not (`rules.md` > What this design asks of other
Units > D1). Every row states its source store and what it prints when there is nothing to
print, because a section that vanishes when empty is the same defect as a section that was
never built.

| # | Title as printed | What it prints | Source | When there is nothing |
|---|---|---|---|---|
| 1 | `1. Summary` | workspace name and slug; the run id; the run's window when the read supplies it (D1); files read, rows imported, rows skipped, duplicates skipped, records analysed; the per-file table (file, outcome, imported, skipped); the generation time; the feedback submission dates present in the workspace and how many records exist | C7 `runId`, `counts`, `files`; `workspaces.name/slug`; this Unit's scoped read of `feedback_records.submitted_at` | Never empty — the run exists, so the counts exist. When `records analysed = 0` it adds: "This run completed without analysing any record, so sections 2 to 6 report no measurement." |
| 2 | `2. Satisfaction (sentiment-derived)` | CSAT, NPS, the mean sentiment score, and the positive / neutral / negative / analysed counts; each with its derivation beneath | C7 `metrics` (U1 computes; BR6.1–BR6.3) | Every figure reads "n/a — no analysed records", with the line "Nothing in this section should be read as zero." |
| 3 | `3. What customers loved` | rank, theme, category, mention count, mean intensity — every theme above the threshold, in the read's order | C7 `loved` (rebuilt from `analysis_results`; themes ranked by BR5.2, thresholded by BR5.3) | "No loved theme met the reporting threshold of {THEME_MIN_MENTIONS} mentions in this run." Parameterised from settings, never a hardcoded number. |
| 4 | `4. What customers complained about` | the same table for the complaint polarity, at the same heading level and with the same shape (BR5.9) | C7 `complained` | "No complaint theme met the reporting threshold of {THEME_MIN_MENTIONS} mentions in this run." |
| 5 | `5. Recommended actions` | rank, theme, action, evidence — one row per recommendation, in the read's order | C7 `recommendations` for the run (BR5.6), with each row's **theme title taken from the `complained` entry whose `themeId` equals the recommendation's `themeId`** | "No recommendation: no complaint theme met the {THEME_MIN_MENTIONS}-mention threshold, so there was nothing to act on." When a recommendation's `themeId` matches no complaint entry — possible only if the read is inconsistent with itself — the theme cell prints "theme no longer in this run" rather than the opaque id |
| 6 | `6. Trends since the previous run` | theme, direction, percentage change, computed time — one row per stored trend point | C7 `trends` for the run, plus `previousRunId` (D1) | Three distinct sentences, chosen by BR11.12: "No trend change to report." / "This is the first completed run, so there is nothing to compare." / "No theme changed frequency against the previous run." |

**The rule that makes this cheap and safe: the report renders, it does not compute.**
Themes, ranking, the threshold, the three figures, the recommendations and the trend
comparison are U1's rules. If this Unit rebuilt any of them, the product would have two
definitions of "what customers complained about", and the report and the dashboard would
be free to disagree. So the report calls the same read the screen calls and prints its
result — which is also why U1's own NFR design describes that read as composed "for the
screen and the report from **one** resolved run".

Two consequences, both deliberate:

- **Section order is the read's order.** Sections 3 to 5 print the array as returned and
  number it; section 6 orders by absolute change because a change list has no rank and
  the largest movement is the useful first line. Nothing is re-sorted by mention count
  here, so a reader comparing the screen and the paper is never told a different story.
- **Section 4 is not a mirror of section 3.** A run can love nothing and complain about
  three things; each section states its own case (BR5.7's posture).

## WF10 — download the PDF

**Trigger.** A signed-in person presses Download PDF on a report entry point.

**Preconditions.** A valid session in a workspace. The workspace has at least one
completed run.

**Postconditions.** The browser receives one `application/pdf` attachment whose six
sections reflect the last completed run; nothing is written anywhere.

```mermaid
sequenceDiagram
    participant P as Person (any role)
    participant W as Web client (U5)
    participant A as API route (U4)
    participant U as U1 dashboard read (C7)
    participant DB as PostgreSQL

    P->>W: presses Download PDF
    W->>A: GET /api/reports/pdf
    A->>A: resolve session and workspace
    A->>A: format is pdf, so continue
    A->>U: dashboard(workspace)
    U->>DB: last completed run, its results, themes, recommendations, trends
    U-->>A: runId, counts, files, metrics, loved, complained, recommendations, trends
    alt no completed run
        A-->>W: 409 conflict, no document
    else run resolved
        A->>DB: earliest and latest submitted_at in the workspace
        A->>A: compose six sections and their facts
        A->>A: stamp run, generation time and labels
        A->>A: render with reportlab
        A-->>W: 200 application/pdf, attachment, no-store
    end
```

Text fallback: the route resolves the session and workspace, confirms the format, calls
U1's dashboard read once, and answers 409 if that read names no completed run. Otherwise
it makes one small scoped read for the workspace's submission dates, composes the six
sections into facts, stamps the run and the generation time, renders the PDF with
reportlab, and returns it as an attachment that must not be cached.

**Steps.**

1. `resolve_session` — 401 when there is no usable token, 403 when the caller belongs to
   no workspace or names one they are not a member of (BR11.1).
2. `assert_role(session, ("owner", "admin", "member"), "read reports")` — the whole point
   of the set being all three is that the assertion refuses nobody today and stops a
   fourth role from inheriting the grant by default (BR11.1).
3. `build_dashboard(db, session, settings)` — one call. It returns `runId: None` for a
   workspace with no completed run, and that single fact decides the 409, so the status
   and the content can never disagree (BR11.2).
4. Read the workspace's record count and its submission-date range, and **never by
   fetching the rows**: `scope(db, session, "feedback_records", "id", count="exact").limit(1)`
   for the count — the same shape `records_export.count_records` uses, because a bare
   select is bounded by the project's PostgREST row cap and would report a 1,500-record
   workspace short — then two bounded ordered reads for the earliest and the latest
   `submitted_at` (`order("submitted_at").limit(1)` ascending and descending, with rows
   whose date is null excluded by `is_("submitted_at", "not.null")` semantics spelled out
   in the query, not filtered in Python). When the count is unavailable the section prints
   "n/a — the workspace's record count could not be read" rather than a number, and when
   no record carries a date the period prints "no submission dates recorded" (BR11.7's
   posture: absence is never rendered as a measurement).
5. Compose: build a `ReportRunFacts`, turn `metrics` into `SatisfactionFigure`s using the
   payload's own `csatIsProxy` / `npsIsProxy` flags, emit `ReportFact`s section by
   section, and answer the empty case with the section's one constant sentence
   (BR11.3, BR11.6, BR11.7, BR11.9, BR11.12).
6. Render (§ How the PDF is built) and answer with `Content-Type: application/pdf`,
   `Content-Disposition: attachment; filename="<slug>-report-<run8>-<date>.pdf"` and
   `Cache-Control: no-store` (BR11.15, BR11.10).

**Failure paths.**

| Condition | Answer | What the person sees |
|---|---|---|
| No session | `401` `unauthenticated` | the sign-in screen |
| Session in no workspace | `403` `forbidden` | "Create a workspace first." (U1's message) |
| `X-Workspace-Id` names a workspace the caller is not in | `403` `forbidden`, field `select_workspace` | "This account is not a member of that workspace." |
| The caller belongs to more than one workspace and the request names none | `403` `forbidden`, field `select_workspace` | "This account belongs to more than one workspace; name one with the X-Workspace-Id header." — the report entry points always send the header, so this is a client bug surfaced honestly rather than a case a person can reach from the product |
| Format outside `{pdf, csv}` | `422` `invalid_input`, field `format` | the client's own bug, surfaced honestly |
| No completed run | `409` `conflict` | "This workspace has no completed analysis yet. Run analysis, then download the report." |
| Composition or rendering raised | `500` `report_render_failed`, redacted cause, logged with the run id | "The report could not be built. Try again." |
| Database unavailable | `503` `database_unavailable` | "Something went wrong; try again." |

No path returns a zero-byte file, a truncated file, or a 200 with no attachment
(BR11.14).

## WF11 — download the report CSV

**Trigger.** A person presses Download CSV in the same place.

**Postconditions.** The browser receives one `text/csv` attachment carrying exactly the
facts the PDF prints, one row per fact.

```mermaid
sequenceDiagram
    participant P as Person (any role)
    participant A as API route (U4)
    participant U as U1 dashboard read (C7)

    P->>A: GET /api/reports/csv
    A->>A: resolve session and workspace
    A->>U: dashboard(workspace)
    alt no completed run
        A-->>P: 409 conflict
    else run resolved
        A->>A: compose the same facts as the PDF
        A->>A: write rows, neutralise text cells, add BOM
        A-->>P: 200 text/csv, attachment, no-store
    end
```

Text fallback: the same composition as the PDF, written as rows instead of tables — one
header line, then one line per fact in section order, then a `no_data` line for a section
that had nothing, with text cells neutralised and a BOM so a spreadsheet reads accents.

**The columns**, always, in this order:

```
section,item,rank,value,unit,label,note
```

Four properties of that shape are decisions, not accidents:

- **One row per fact, not one row per record.** The report has no records to tabulate
  (BR11.5); it has facts. A wide sparse table — a satisfaction column blank on every theme
  row — would hide exactly which facts exist.
- **`section` and `item` are machine keys**, so a script filters `section=satisfaction`
  without parsing prose.
- **`label` is the human string from the PDF**, so the two documents can be compared line
  by line by eye as well as by count.
- **`note` carries the evidence, the basis, or the empty-case sentence**, which is what
  lets a `no_data` row reproduce the PDF's wording character for character (BR11.8).

Row families:

| Section | `item` values | `value` / `unit` | `label` | `note` |
|---|---|---|---|---|
| `summary` | `document_type`, `workspace`, `workspace_slug`, `run_id`, `run_started_at`, `run_finished_at`, `generated_at`, `files_read`, `rows_imported`, `rows_skipped`, `duplicates_skipped`, `records_analysed`, `feedback_date_from`, `feedback_date_to`, `workspace_records` | the value; `id`, `timestamp`, `count`, `date`, or empty for text | the printable name | the long-form sentence where one exists |
| `summary` (per file) | `file_outcome`, `file_rows_imported`, `file_rows_skipped` | the outcome / the count | the file's name | the file's reason when it was unreadable. Three items, one `label`: the PDF prints the same three facts plus that label in one table row, so the fact list is the shared thing and neither format is derived from the other |
| `satisfaction` | `csat`, `nps`, `sentiment_score`, `positive`, `neutral`, `negative`, `analysed`, `satisfaction_note` | the number; `%`, `score`, `count` | `CSAT (sentiment-derived proxy)` and so on | `Sentiment-derived proxy, not a surveyed rating.` for the labelled rows; the derivation for the rest |
| `loved` / `complaints` | `theme` | mention count; `count` | the theme title | `category=<Category>; mean_intensity=<0.42>` |
| `recommendations` | `recommendation` | the action text; `action` | the theme title | the evidence sentence |
| `trends` | `trend` | signed percentage change; `percent_change` | the theme label | `direction=up; computed_at=<iso>` |
| any | `no_data` | empty | empty | the section's constant empty-case sentence |

The signed `value` and the `direction` note in a trend row say the same thing twice. That
redundancy is deliberate and enforced: the number is what a spreadsheet computes with and
the word is what a reader reads, and a row where they disagree is a defect rather than a
formatting choice.

**Shape.** `text/csv; charset=utf-8`, UTF-8 **with a BOM** (the same decision U3 made for
its export, so both files open correctly in Excel), CRLF line endings, one header row
always present, quoted by the standard `csv` module rather than by hand.

## Two documents, two names

The unit constraint is that the report and U3's records export "must remain
distinguishable". Two files whose names both end in `-csv` is how a product confuses its
users, so the two are separated on four axes at once — any one of them would do, and a
person should not have to know which one to rely on.

| | Report CSV (U4) | Records CSV (U3) |
|---|---|---|
| Filename | `<slug>-report-<run8>-<date>.csv` | `<slug>-records-<date>.csv` |
| Route | `GET /api/reports/csv` | `GET /api/records/export` |
| Who may download it | owner, admin **and member** (FR1.3) | owner or admin only (FR7.1) |
| Header line | `section,item,rank,value,unit,label,note` | `id,text,submitted_at,rating,customer_name,source,category,sentiment` |
| Row meaning | one report fact (a figure, a theme, an action, a trend) | one feedback record |
| Contains record text | never (BR11.5) | always, by definition |
| Contains the run id | yes, in the name and in the rows | no; it carries the last completed run's analysis as columns |
| Purpose | circulate the summary; the same content as the PDF | take the raw data out for another tool |

The rule that keeps them apart is BR11.10, and its violation clause is the sentence that
matters: a file named `report` never carries record rows, and a file named `records` never
carries aggregates.

## Where the sentiment-derived label appears

FR6.3 and BR6.1 say a figure derived from sentiment is labelled as a proxy. Exactly these
places, in both documents — not "in the report somewhere", because a label in one place
and not another is how a reader learns to trust the number that lacks it.

| Document | Location | Text |
|---|---|---|
| PDF | Section 2 heading | `2. Satisfaction (sentiment-derived)` |
| PDF | Inline, after each of CSAT, NPS and the mean sentiment score | `62.5% (sentiment-derived proxy)` |
| PDF | Caption of the positive / neutral / negative / analysed counts | `Classification counts (sentiment-derived)` |
| PDF | Beneath section 2's table | "These figures are derived from model sentiment, not from a survey. CSAT is the share of positive records; NPS is the positive share minus the negative share; the sentiment score is the mean of the record scores." |
| PDF | Footer, every page | `Sentiment-derived figures are proxies, not surveyed ratings.` |
| PDF | Page 1, above section 1 | the same sentence in the standing note block |
| CSV | `label` of each satisfaction row | `CSAT (sentiment-derived proxy)`, `NPS (sentiment-derived proxy)`, `Sentiment score (sentiment-derived proxy)` |
| CSV | `note` of each satisfaction row | `Sentiment-derived proxy, not a surveyed rating.` |
| CSV | one `summary` row | `satisfaction_note` filed under **section 2** — the same sentence the PDF prints beneath the table, never under `summary` |

The label is not written from memory: `csatIsProxy` and `npsIsProxy` come back on the
payload, and the label follows them (BR11.6). The day U1 stops calling CSAT a proxy, the
report stops saying so — a label that cannot outlive the fact behind it.

## How the PDF is built

C4 leaves "the exact PDF section typography" to this stage. These are the decisions.

**Composed in the request, on demand.** Not produced ahead, not cached. Three reasons,
in order of weight: the report must reflect the *last completed run*, and a stored
artefact is a second thing to invalidate every time a run finishes (U1's tech-stack
decisions rejected exactly that); there is no job infrastructure to produce one ahead on a
single Uvicorn worker, and a background render on that worker would block a request
anyway; and a document that is a pure function of `(workspace, run, format)` cannot be
staler than the run it names.

**Aggregate-only, so the size does not follow the record count.** This is the answer to
"what happens on a 512 MB instance with thousands of records". The PDF prints themes,
recommendations, trends, counts and figures — never a record's text (BR11.5). A run over
5,000 records produces the same document as a run over 50, because the rows are aggregates
that collapsed those records already:

| What is held | Bound | At 1,500 records | At a pathological ceiling |
|---|---|---|---|
| The dashboard read | U1's own peak, already accepted for the screen (PR-1) | ~1,500 result rows × 5 columns, a few MB | the same shape |
| The fact list | O(themes + recommendations + trends) | tens to a few hundred rows | 5,000 themes → ~25,000 cells |
| reportlab's flowables | one `Table` plus that section's `Paragraph`s | a few thousand objects, single-digit MB | ~60 A4 pages, tens of MB |
| The rendered bytes | one `BytesIO`, returned as one response | 100–300 KB | 1–3 MB |

The honest statement of the risk: the only part that is not bounded by construction is
the theme count, because FR4.6 forbids a top-N cut and this design will not truncate a
report to make a graph small. The mitigation if a measurement ever shows the ceiling is
real is mechanical, not a product change: give the theme table an on-demand row source so
flowable count stays constant. It is recorded as an NFR12 item rather than assumed away.

**Fonts, and what happens to a character we cannot draw.** The body text uses `Vera` and
`VeraBd`, which ship inside the `reportlab` package — no binary in this repository, no
download at build time, and coverage of Latin, Greek and Cyrillic rather than Helvetica's
Latin-1. A code point outside the face's character map is substituted with U+FFFD and
counted in one log line naming the section and the count, never the text (BR11.13). A
download never fails over a glyph, and a Japanese or Tamil theme title is visibly
replaced rather than silently mangled or raised as a 500.

**Markup, and why a title cannot be swallowed.** reportlab's `Paragraph` parses its input
as XML, so an unescaped `<` is markup, not text. Measured on the installed 5.1.0: the theme
title `reply to <support@example.com> please` renders as `reply to please`, and
`<b>unclosed bold` raises `ValueError` — which is the route's `500`. Every theme title is
model-written prose derived from customer text, so angle brackets are ordinary input, not
an edge case.

One rule covers it: **every string this Unit hands a `Paragraph` passes through one
escaping function that replaces `&`, `<` and `>` with their entities, exactly once**
(BR11.16). It runs in the PDF renderer, on the value as it is about to be printed — not on
the shared fact, which the CSV writer also reads and where an escaped `&amp;` would become
literal text in the file. Markup is never interpreted in this product: there is no bold, no
link and no emphasis from customer text, in either format. Two consequences are asserted:
a theme titled `reply to <support@example.com> please` prints character for character in
both formats, and a theme titled `<b>unclosed` still yields a 200 with the title intact.

**Display precision.** A figure is printed at the precision its source carries, and the
same function formats it for both documents, so the paper and the CSV cannot disagree:
CSAT one decimal (as `metrics.py` produces it), NPS one decimal (`nps_score` is a float,
not an integer), the sentiment mean three decimals, `meanIntensity` two, and
`deltaPercent` one with an explicit sign. A figure is
never printed at float repr (`0.4244444444444444`), and a null prints `n/a` under BR11.7
rather than `0.0`.

**Layout.** A4 portrait, 18 mm side margins, 174 mm of usable width.

| Element | Type | Detail |
|---|---|---|
| Title block | VeraBd 18 pt, then 12 pt | workspace name, then `Customer feedback report` |
| Standing note | Vera 8.5 pt, grey | the sentiment-derived sentence, once, above section 1 |
| Section heading | VeraBd 13 pt | numbered, with a 0.5 pt rule beneath and a 60 mm conditional page break so a heading never strands at a page foot |
| Section caption | VeraIt 9 pt | what the section contains and which run it comes from |
| Body and tables | Vera 10 pt / 8.5 pt | header row VeraBd, `repeatRows=1`, horizontal rules only, 3 pt cell padding |
| Empty case | VeraIt 9 pt | the section's constant sentence, in the section, under its heading |
| Footer | Vera 7.5 pt | `report <run8> · <slug>` / `page N of M` / the proxy sentence |

Column widths per section, summing to 174 mm: summary key/value 60 + 114, per-file 90 +
30 + 27 + 27; satisfaction 70 + 40 + 64; loved and complaints 12 + 77 + 30 + 27 + 28;
recommendations 12 + 40 + 80 + 42; trends 86 + 26 + 26 + 36. Long cells wrap as
`Paragraph`s — reportlab truncates a plain string at the frame edge without saying so, and
a silently truncated theme title in a report is a wrong number's cousin.

No colour carries meaning: rules are grey, text is near-black, and the document is legible
printed in greyscale. No table of contents — six sections do not need one. Sections are
never collapsed, never abbreviated, and never omitted (BR11.3).

## Who may read a report

FR1.3 grants report reads to every role. The refusal a caller actually meets is therefore
the session, not a role test:

| Caller | Answer | Where it comes from |
|---|---|---|
| No bearer token, or an invalid/expired one | `401` `unauthenticated` | `resolve_session` (BR7.1) |
| A valid session that belongs to no workspace | `403` `forbidden`, action `create_workspace` | `resolve_session` (BR7.1) |
| A valid session naming a workspace it is not a member of | `403` `forbidden`, action `select_workspace` | `resolve_session` (BR7.1) |
| An outsider — a person from another business | the same `403`; there is no workspace identifier in the URL to address, so no report route can be pointed at another business | the session *is* the tenancy check (BR7.3) |
| Owner, admin or member | `200` and the file | BR11.1 |

The outsider row is the important one: `/reports/{format}` carries no workspace id, so
there is nothing to forge. The tenancy decision was made upstream, in the token, and this
Unit cannot widen it. That is a different shape from U3's records export, which is
restricted to owner and admin *and* scoped — and the difference is deliberate, because
FR7.1 restricts the raw data and FR1.3 does not restrict the summary.

## Data this Unit touches

| Table | Read | Written |
|---|---|---|
| `import_runs` | via C7, one run | never |
| `import_run_files` | via C7, that run's files | never |
| `analysis_results` | via C7, that run's results | never |
| `themes`, `recommendations`, `trend_points` | via C7 | never |
| `feedback_records` | yes — through the session | never: a `count=exact` read with `limit(1)` for the workspace's record count, plus two bounded `order("submitted_at").limit(1)` reads for the earliest and latest date, never the rows themselves |
| `workspaces` | the name and slug, through the session | never |

Nothing is inserted, updated or deleted by this Unit, and no table is created (see
`entities.md`, "The `Report` entity, and why it is not a table").

## Acceptance scenarios

Every row names the Unit that owns the criterion when it is shared: U1 computes, U4
renders, U5 offers the control.

| ID | Owner | Given | When | Then |
|---|---|---|---|---|
| AC2.4.1 | U4 renders, U1 supplies the data | a completed run | the PDF is downloaded | it contains, in order, summary, satisfaction, loved themes, complaints, recommendations and trends — all six, each with a heading |
| AC2.4.2 | U4 | a completed run | both documents are downloaded | the CSV and the PDF are two renderings of **one** composed fact list per section, so they cannot disagree about what a section contains. The test does not count lines: it composes the facts once, renders both formats from that list, and asserts per section that (a) the CSV's rows for that section equal the list's items, (b) the PDF's rendered cells for that section equal the same items, and (c) the CSV writes a `no_data` row exactly when the section's `emptyCase` was chosen. A fact carries a section, an `item`, a value and a unit — not an id — so nothing is matched by id |
| AC2.4.3 | U4 | the report's satisfaction section | it is read | each figure carries "sentiment-derived proxy", in the PDF inline and in the footer, and in the CSV's `label` and `note` |
| AC1.5.2 | U4 produces, U5 offers the control | a completed run in the walkthrough | the person downloads the report | a PDF **and** a CSV arrive, both non-empty, both naming the same run |
| AC1.2.5 | U1 and U3 enforce the role, U4 serves, U5 shows the control | a signed-in member | they open a report entry point and download | both files download; the records export remains refused (`403`) |
| AC4.2.2 | U1 owns the rule, U4 obeys it | a request with no token | it reaches `/api/reports/pdf` (a value of the `format` enum) | `401`, and no file is produced |
| AC4.2.3 | U4 | two workspaces, each with a completed run | a caller of one downloads a report | only their workspace's figures appear; the file names their run id, never the other's |
| AC4.3.1 | U4 | a render that raises | the download is answered | `500` `report_render_failed`, logged with the run id and the exception type, no stack trace and no text in the body |
| AC4.3.2 | U4 | any log line this Unit writes | it is inspected | it names a section, a run id or a count — never a theme title, a record text, a name or an email (BR11.13's substitution line included) |
| AC4.3.3 | U4 | any request URL | it is inspected | it carries only `/api/reports/{pdf\|csv}` — no record content, no address, no name |
| AC4.3.4 | U4 | any error body this Unit returns | it is read | it carries a code, one sentence and at most a field name; no customer data |
| AC4.5.1 | Build and Test verifies the floor; every Unit contributes | this Unit's tests run with the rest | coverage is measured | this Unit's modules count toward the whole-repository floor, and its own rules are covered by its own tests |
| BR11.2 | U4 | a workspace with no completed run | any report format is requested | `409` `conflict` with the "run analysis first" message, and no document |
| BR11.14 | U4 | a format outside `pdf` and `csv` | it is requested | `422` `invalid_input` naming `format`, before any read |
| BR11.3 | U4 | a run that analysed nothing | the PDF is downloaded | all six headings are present; section 1 says so, sections 2–6 each print their own empty-case sentence, and no section is blank |
| BR11.7 | U4 | a run whose analysed count is zero | section 2 is read | every figure reads "n/a — no analysed records"; no figure reads `0`. Reached through the composer's input, not through the route: `runs.py` sends a run with no usable records to `completed_no_usable_records`, which `last_completed_run` does not serve, so the route's own answer for that workspace is the `409` of BR11.2 |
| BR11.7 | U4 | a run whose only analysed records are neutral | section 2 is read | CSAT renders `0.0%` — a measurement, not an absence — and the counts show the neutral records |
| BR11.5 | U4 | a record whose text is a customer's complaint and a name column | the report is produced | neither the text nor the name appears in either format, at any page or in any row |
| BR11.8 | U4 | a workspace with loved themes and no complaint theme | both formats are produced | section 3 renders in full, section 4 prints its empty-case sentence, and the CSV carries the identical sentence in a `no_data` row |
| BR11.9 | U4 | a run whose complaint view holds five themes | the report is produced | five rows, numbered 1–5, in the read's order, with none dropped and none re-sorted |
| BR11.10 | U4 | both exports downloaded into one folder | the folder is sorted | `…-report-<run8>-<date>.csv` and `…-records-<date>.csv`; opening them shows different headers and different row meanings |
| BR11.11 | U4 | a theme titled `=SUM(A1:A9)` | the report CSV is opened in a spreadsheet | it appears as text, not as a formula |
| BR11.11 | U4 | a trend of −12.5% | the report CSV is opened | the value is the number −12.5 with its sign intact, and the `note` says `direction=down` |
| BR11.12 | U4 | a workspace's first completed run | section 6 is read | "This is the first completed run, so there is nothing to compare." |
| BR11.12 | U4 | a second run in which no theme changed frequency | section 6 is read | "No theme changed frequency against the previous run." |
| BR11.12 | U4, with D1 absent | a read that does not return `previousRunId` | section 6 is read | "No trend change to report." — the document claims nothing about a predecessor |
| BR11.13 | U4 | a theme title containing a character the font lacks | the PDF is downloaded | the download succeeds, the character is replaced, and one log line names the section and the count |
| BR11.14 | U4 | a composition that raises mid-render | the request is answered | `500` with the named code; no partial or zero-byte attachment and no 200 |
| BR11.15 | U4 | a run completes between a PDF and a CSV download | both files are inspected | each names its own run id and generation time in section 1 and in its filename, so they are visibly two runs, never silently mixed |
| BR11.16 | U4 | a theme titled `reply to <support@example.com> please` | both formats are produced | the title prints character for character in both, the angle brackets appear literally, and nothing is swallowed |
| BR11.16 | U4 | a theme titled `<b>unclosed` | the PDF is downloaded | `200` with the title intact — the markup is printed, never interpreted, and the download cannot fail on it |
| BR11.17 | U4 | a theme whose mean intensity is `0.4244444444444444` | both formats are produced | both print `0.42`; neither prints the float repr, and CSAT, the sentiment mean and a trend's change each print at their stated precision in both |

## Contract amendments this design requires

Each names the owner of the change. C4's owner is this Unit, so the C4 rows are decisions
it takes; the C7 row is additive and belongs to U1 (contract rule 3: consumers ignore
unknown fields, so adding them is safe).

| Contract | Change | Owner | Why |
|---|---|---|---|
| C4 | `422` documented for a format outside `{pdf, csv}`, field `format` | U4 | The route's path parameter is an enum; leaving it undocumented would make a real refusal look like a defect |
| C4 | `500` `report_render_failed` documented, with a redacted cause | U4 | NFR6 wants a named failure with a retry, not a generic 500 |
| C4 | The 409 message is fixed as "no completed analysis yet — run analysis, then download the report" | U4 | U5 renders the message; the contract's `409 No completed run` did not say what it means in words |
| C4 | Both responses carry `Cache-Control: no-store`, and the filename is `<slug>-report-<run8>-<date>.<ext>` | U4 | A cached report is a stale report, and the name is half of how the two documents stay distinguishable |
| C4 | **No** `?runId=` pin parameter in v1 | U4 | Each document names its own run in the text and the filename, so a download that straddles a run boundary is visible, not wrong. A pin would add two failure modes and a U5 change for a race that changes no figure; it stays available as an additive change if a workflow ever needs to re-issue a specific run's report |
| C7 | Three additive fields on the dashboard read: `startedAt`, `finishedAt`, `previousRunId` | U1 (consumed here) | The run window is on the run row U1 already selects; the predecessor is BR5.5's rule, and re-deriving it here would create a second definition of which run came last (dependency D1) |
| C7 | **Note 6 withdrawn**: the per-record export (`GET /api/records/export`, its eight columns and its owner-or-admin rule) is U3's, already built and reviewed | U3 (recorded here so a reader of C7 is not told otherwise) | `unit-of-work.md` gave the per-record export to U3 and said U4 "does not own" it; note 6 was written before that was settled. U4 composes the six-section PDF and the report CSV only |

## NFR posture

Carried into NFR Requirements as NFR12 items; nothing here is a measured claim.

| Concern | How this Unit meets it | Evidence in this design |
|---|---|---|
| Latency | One dashboard read (already budgeted for the screen), one count and two bounded one-row date reads, one in-memory render | PR-7's ≤10 s at 1,500 records is U1's number and this Unit's target; measured in NFR12 |
| Memory on a 512 MB instance | Aggregate-only composition bounds the document by themes, not records | § How the PDF is built, with the arithmetic |
| The 15-minute sleep / ~30 s wake | The document adds no retry and no background job; the client's timeout is raised to 60 s (D2) | WF10 failure paths |
| Privacy | No record text, no name, no email, no address in either format; the only log line about text counts characters, never quotes them | BR11.5, BR11.13 |
| Failure visibility | A named 500, a logged cause, no substitute document | BR11.14 |
| Tenancy | The session is the only source of the workspace; no route parameter can address another business | § Who may read a report |
| Restart safety | Nothing is held between requests, so a restart mid-download loses a render, not data | BR11.4 |
| Cost | Rendering is CPU on the existing instance; no provider call, no storage, no queue | Scope Out |

## Open questions carried into NFR Requirements

1. **The measured p95 of a PDF download at 1,500 records**, warm and cold. PR-7 sets 10 s
   before the cold start; whether a 60 s client timeout (D2) covers the worst case a person
   can meet — a sleeping instance plus a full render — is a measurement, not a design
   choice.
2. **The page count and render time at the pathological theme ceiling** (thousands of
   distinct themes). If the measurement says the flowable count must stop growing with the
   theme list, the change is an on-demand row source inside the renderer, and this
   specification's facts, sections and outputs do not change.
3. **Whether a member's download should be rate-limited.** Nothing in FR6 asks for it and
   the document is CPU-cheap, so v1 has no report-side limit; if NFR12's cost model wants
   one, it lands here rather than in U1's run rules.
