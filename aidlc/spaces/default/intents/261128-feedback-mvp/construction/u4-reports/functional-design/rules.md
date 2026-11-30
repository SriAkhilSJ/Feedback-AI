# Business Rules — u4-reports

**Stage:** Functional Design · **Unit:** U4 `u4-reports` · **Date:** 2026-11-29
**Upstream:** `inception/requirements-analysis/requirements.md` (FR6.1–FR6.3), `inception/user-stories/stories.md` (US2.4, US1.5, US1.6), `inception/units-generation/unit-of-work.md` (U4's two constraints), `inception/contract-design/contract-summary.md` (C4, C7), `construction/u1-walking-slice/functional-design/rules.md` (BR5, BR6, BR7, BR8 — referenced, never restated)

BR11 covers report composition and download. It continues U1's BR1–BR8, U2's BR9 and
U3's BR10. Every rule below is about producing a document; **none of them computes a
figure**, because the figures, the ranking and the trends are U1's rules and this Unit
only renders their results.

Two rules are blunt on purpose. BR11.5 keeps every record's text and every submitter's
identity out of the report — the reason the document is small, circulable and safe is the
same reason. BR11.12 refuses to let a trend section guess why it is empty.

```yaml
rules:
  - id: BR11.1
    statement: Every member role reads the report; the refusal is the session.
    category: authorization
    applies_to: ReportDocument
    trigger: A report download is requested
    logic: IF the request carries no valid session THEN refuse 401; IF the session belongs to no workspace, or names a workspace the caller is not a member of THEN refuse 403; ELSE serve the document, whatever the role — owner, admin and member all read reports, and the route asserts that set so a future fourth role does not inherit the grant silently
    violation: a caller outside the workspace never receives a document, and no owner, admin or member is ever refused one
    source: FR1.3, NFR1, AC1.2.5, BR7.1, BR7.2

  - id: BR11.2
    statement: The report reflects the last completed run, and only that.
    category: constraint
    applies_to: ReportRunFacts
    trigger: A report download is requested
    logic: Resolve the workspace's most recently finished completed run in the same read that serves the dashboard; IF none exists THEN refuse 409 and produce no document; ELSE compose from that run alone, never from a run that is queued, reading, analysing, failed, or completed with no usable records
    violation: half-written analysis never appears in a document, and no document ever mixes two runs' figures
    source: FR6.1, BR5.8, BR5.5

  - id: BR11.3
    statement: Six sections, always, in a fixed order.
    category: constraint
    applies_to: ReportSection
    trigger: A document is composed
    logic: ALWAYS render 1 Summary, 2 Satisfaction, 3 What customers loved, 4 What customers complained about, 5 Recommended actions, 6 Trends since the previous run, in that order, in both formats; IF a section has no facts THEN print its one constant empty-case sentence
    violation: no section is ever omitted, merged, reordered, or left silently blank
    source: FR6.1, AC2.4.1

  - id: BR11.4
    statement: The PDF is composed inside the request, from the one read that also serves the screen.
    category: constraint
    applies_to: ReportDocument
    trigger: A PDF is requested
    logic: ONE dashboard read per request; compose and render synchronously from its result; store nothing and read no figure a second time
    violation: there is never a second source of truth for a number, and a stale stored artefact is never served in place of the run it claims to reflect
    source: C4, C7, U1 PR-7

  - id: BR11.5
    statement: The report carries aggregates only — no record text and no one's identity.
    category: constraint
    applies_to: ReportDocument
    trigger: Any fact is composed
    logic: IF a fact would carry a feedback record's text, a submitter name, a submitter email, a submitter address or a customer name THEN it is not composed at all; every row is a theme title, a recommendation, a trend point, a count or a figure
    violation: a customer's words or identity never enter a document that any role may circulate; the records CSV stays the only export that carries them, and only for an owner or an admin
    source: FR6.1, NFR4, FR7.1, BR10.6

  - id: BR11.6
    statement: Every satisfaction figure is labelled sentiment-derived, and the label follows U1's own proxy flags.
    category: calculation
    applies_to: SatisfactionFigure
    trigger: Section 2 is composed
    logic: IF metrics.csatIsProxy THEN the CSAT label reads "CSAT (sentiment-derived proxy)", and the same for NPS; the sentiment score and the positive, neutral and negative counts carry the same label, so does the section heading, the derivation printed beneath the table, and the PDF footer repeats the sentence on every page; the CSV repeats it as a summary row. The derivation sentences are this Unit's own constants — because C7's payload carries no `basis` field — each quoting the formula in `backend/app/services/metrics.py` by name, with a test that fails when that formula's text or shape changes, so the wording cannot drift from the code that computes the figure
    violation: a proxy figure is never presented as a surveyed rating or a measured score, the label is never hardcoded against a payload that has stopped declaring the proxy, and a derivation sentence never describes a formula the code no longer uses
    source: FR6.3, FR5.1, BR6.1, BR6.2, AC2.4.3, backend/app/services/metrics.py

  - id: BR11.7
    statement: A figure with no measurement is reported as not applicable, never as zero.
    category: calculation
    applies_to: SatisfactionFigure
    trigger: Section 2 is composed
    logic: IF a metric value is null THEN print "n/a — no analysed records" and never 0, 0.0 or an empty cell; IF metrics.records is 0 THEN every figure is not applicable and sections 3 to 6 state their empty cases
    violation: absence is never rendered as a measurement, and a reader is never told the business scored zero
    source: BR6.3, FR6.1

  - id: BR11.8
    statement: Both documents carry the same facts.
    category: constraint
    applies_to: ReportFact
    trigger: Either format is produced
    logic: Compose one list of facts; ALWAYS print every fact in the PDF and write every fact as exactly one CSV row keyed by section and item; ALWAYS use the same constant sentence for a section's empty case in both formats
    violation: no figure, theme, recommendation or trend appears in one document and not the other, and the two can never disagree about a number or about what an empty section means
    source: FR6.2, AC2.4.2

  - id: BR11.9
    statement: The report prints every item the read returns, in the read's order, numbered — and section 6 states its own order.
    category: calculation
    applies_to: ReportSection
    trigger: Sections 3 to 6 are composed
    logic: Print every theme, recommendation and trend point the read returns, with no truncation and no top-N cut, keeping the array order for sections 3 to 5 and numbering 1..n; order section 6 by absolute percentage change descending, then theme label ascending; a tie anywhere falls back to the label's casefolded order
    violation: the report never drops an item the dashboard shows, never presents a different order from the dashboard in sections 3 to 5, and section 6's own defined order is never mistaken for the read's, so a reader comparing the two is never told a different story
    source: FR4.6, FR4.8, BR5.2, BR5.6

  - id: BR11.10
    statement: The report and the records export are distinguishable by filename, by header and by content.
    category: constraint
    applies_to: ReportFilename
    trigger: Any file is produced
    logic: ALWAYS name the report "<slug>-report-<run8>-<date>.<ext>" and never reuse the word "records"; ALWAYS open the report CSV with "section,item,rank,value,unit,label,note" and a first data row "summary,document_type,,report,,,"; never write a record's id or text into a report row
    violation: a file named "report" never carries record rows, a file named "records" never carries aggregates, and the two can never be confused by a person sorting a download folder or by a script reading a header
    source: FR6.2, FR7.1, BR10.7, U4 unit constraint

  - id: BR11.11
    statement: A text cell a spreadsheet would execute is neutralised, and a number stays a number.
    category: constraint
    applies_to: ReportFact
    trigger: A CSV cell is written
    logic: IF a label, note or textual value begins with =, +, -, @, a tab or CR THEN prefix it with a single quote; a numeric value — including a negative percentage change — is written unquoted so its sign survives
    violation: opening the file never runs anything a customer wrote, and a falling trend is never turned into text a spreadsheet cannot compute
    source: FR6.2, BR10.8, D5

  - id: BR11.12
    statement: The trend section says which of three absences it is showing, and never guesses.
    category: calculation
    applies_to: ReportSection
    trigger: Section 6 is composed
    logic: IF previousRunId is absent from the read THEN print "No trend change to report."; IF previousRunId is explicitly null THEN print "This is the first completed run, so there is nothing to compare."; IF previousRunId names a run and no trend point is returned THEN print "No theme changed frequency against the previous run."
    violation: the report never claims a comparison it did not make, never calls a second run the first, and never reports "no change" when what happened was that nothing could be compared
    source: FR4.7, BR5.5

  - id: BR11.13
    statement: A glyph the embedded font cannot draw is replaced, and the download still succeeds.
    category: calculation
    applies_to: ReportDocument
    trigger: The PDF is rendered
    logic: Register the Vera faces that ship inside the reportlab package as the document font; IF a character falls outside the font's character map THEN substitute U+FFFD and count it in one log line naming the section and the count; ELSE draw it
    violation: no download ever fails because of a character in a theme title, and a substituted glyph never carries a customer's text into a log line
    source: FR6.1, NFR6, BR8.3

  - id: BR11.14
    statement: A failed render is refused, never served as an empty or partial document.
    category: policy
    applies_to: ReportDocument
    trigger: Composition or rendering fails, or the format is not recognised
    logic: IF the format is not pdf or csv THEN refuse 422 naming the field "format"; IF composition or rendering raises THEN log the type and the run without any record content and refuse 500 with code "report_render_failed" and a redacted cause; a zero-byte or truncated document is never returned with 200
    violation: a broken report is never mistaken for an empty one, and a failed download never looks like a successful one with no data
    source: FR6.1, FR7.1, NFR6, BR8.2

  - id: BR11.15
    statement: Every document identifies itself and the run it reflects, in its name and in its text.
    category: constraint
    applies_to: ReportDocument
    trigger: Every document
    logic: Section 1 and the PDF footer carry the run id, the generation time, and the run's window when the read supplies it; the filename carries the run fragment and the generation date; the CSV repeats all of these as summary rows
    violation: a document never circulates without saying which run produced it, and two files can never be mistaken for one run's PDF and CSV when they are not
    source: FR6.1, U4 unit constraint "the report reflects the last completed run"

  - id: BR11.16
    statement: Customer-derived text is printed as text in the PDF, never interpreted as markup.
    category: constraint
    applies_to: ReportDocument
    trigger: A string is handed to a PDF flowable
    logic: ALWAYS pass every customer-derived string (theme title, action, evidence, workspace name, file name) through one escaping function that replaces &, < and > with their entities, exactly once, in the PDF renderer, on the value as it is about to be printed; never escape the shared fact, because the CSV writer reads the same value and an escaped &amp; would be a defect in the file; the CSV writes the raw value and its own safety is BR11.11's formula neutralisation; never interpret bold, link or any other markup from that text in either format
    violation: a theme titled with an angle bracket prints character for character in both documents, a CSV cell never contains an HTML entity, and no title can swallow its own words or fail the download
    source: FR6.1, BR11.11, BR11.13, reportlab Paragraph XML parsing (review-01 Critical)

  - id: BR11.17
    statement: A figure is printed at the precision its source carries, identically in both documents.
    category: calculation
    applies_to: SatisfactionFigure, ThemeRow, TrendRow
    trigger: A figure is written to a document
    logic: ALWAYS format CSAT to one decimal, NPS to one decimal (nps_score is a float), the sentiment mean to three decimals, meanIntensity to two and deltaPercent to one with an explicit sign, through one formatting function shared by both renderers; never print float repr; print n/a for a null figure (BR11.7)
    violation: the paper and the CSV never disagree about the same number, and a reader never sees 0.4244444444444444 where the screen shows 0.42
    source: FR6.1, FR6.2, BR6.1–BR6.3, BR11.6
```

## Rules summary

| Group | Rules | Covers |
|---|---|---|
| Access | BR11.1 | FR1.3, NFR1 |
| The run | BR11.2, BR11.15 | FR6.1 |
| Section completeness | BR11.3, BR11.7 | FR6.1, BR6.3 |
| Composition and privacy | BR11.4, BR11.5, BR11.9 | FR6.1, NFR4 |
| The sentiment-derived label | BR11.6 | FR6.3 |
| The two documents | BR11.8, BR11.10, BR11.11 | FR6.2, FR7.1 |
| Trend honesty | BR11.12 | FR4.7 |
| Rendering resilience | BR11.13, BR11.14, BR11.16, BR11.17 | FR6.1, NFR6 |

## Order of enforcement

1. Resolve the session and the workspace (BR11.1) — 401 before any read, 403 before any
   read that could name another business.
2. Assert the report role set (BR11.1). It contains all three roles, so this step refuses
   nobody today; it is the place a fourth role is stopped from inheriting the grant.
3. Validate the format (BR11.14) — 422 before any read.
4. Resolve the run through the one dashboard read (BR11.2) — 409 with its own message, and
   no document.
5. Compose the facts and stamp the document's identity (BR11.3, BR11.5, BR11.6, BR11.7,
   BR11.9, BR11.12, BR11.15).
6. Render the PDF (BR11.4, BR11.13, BR11.14, BR11.16, BR11.17) or write the rows (BR11.8,
   BR11.10, BR11.11, BR11.16, BR11.17).
7. Answer with the file's headers.

Two orderings matter. The format check sits before the read so a typo in a URL costs
nothing, and the run resolution sits before composition so no figure is ever built from a
run this Unit would then have to discard.

## What is borrowed, not restated

| Rule | Owner | How this Unit uses it |
|---|---|---|
| BR5.2 ranking, BR5.3 threshold | U1 | The report prints the read's order and never re-ranks (BR11.9); the threshold is named in the empty-case sentences rather than re-implemented |
| BR5.5 trends compare consecutive runs | U1 | Section 6 renders the stored points and names its absence rather than recomputing a comparison (BR11.12) |
| BR5.6 one action per complaint theme | U1 | Section 5 prints one row per returned recommendation |
| BR5.7 one empty view does not hide the other | U1 | Sections 3 and 4 are independent: either may be empty while the other renders in full |
| BR5.8 the dashboard reads only the last completed run | U1 | BR11.2 is the same rule applied to the document |
| BR5.9 the two views have equal weight | U1 | Sections 3 and 4 have the same heading level, the same table shape and neither is collapsed or abbreviated |
| BR6.1–BR6.3 the three figures and their derivations | U1 | Rendered with their `basis` line; never recomputed, never labelled differently (BR11.6, BR11.7) |
| BR7.1 session, BR7.2 role, BR7.3 tenancy | U1 | `resolve_session` and `assert_role`, called rather than re-decided |
| BR8.2 failures stay visible, BR8.3 no personal data in logs | U1 | BR11.14 and BR11.13 |
| BR10.6 owner or admin only for the records export | U3 | The contrast that makes the report's member access deliberate rather than an oversight (BR11.1) |
| BR10.7 the eight columns of the records export | U3 | Not this Unit's list: the report CSV has its own row shape (BR11.15), and the two documents must stay distinguishable (BR11.10) |
| BR10.8 formula neutralisation | U3 | BR11.11 applies it to text cells and says what it must not do to a number |

## What this design asks of other Units

These are decisions with a named owner, not open questions.

| # | Asks | Owner | Why it cannot be done here |
|---|---|---|---|
| D1 | Three additive fields on the dashboard read: `startedAt`, `finishedAt`, `previousRunId` | U1 | The run window is on the run row U1 already selects, and the predecessor is BR5.5's rule — re-deriving it here would give the report a second definition of which run came last |
| D2 | The report download's client timeout is 60 s, not the generic 30 s | U5 | A cold free instance takes ~30 s to wake before a render that may take up to 10 s (PR-7) |
| D3 | U5 shows the report control to a member | U5 | FR1.3 grants members report reads; the records export is the only download restricted to owner and admin |
