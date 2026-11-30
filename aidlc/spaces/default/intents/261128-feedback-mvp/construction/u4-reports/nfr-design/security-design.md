# Security Design — u4-reports

**Upstream:** `../nfr-requirements/security-requirements.md` (NFR12.7–12.15),
`../functional-design/functional-spec.md` (Who may read a report, How the PDF is built,
Two documents two names), `../functional-design/rules.md` (BR11.1, BR11.5, BR11.11,
BR11.13, BR11.16), `inception/contract-design/contract-summary.md` (C4),
`aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/technology-stack.md`.

## The three surfaces that carry customer-derived text, and their three different treatments

This is the control the whole Unit rests on, and the easiest thing to get wrong by
"sanitising once".

| Surface | What it must survive | Treatment | Rule |
|---|---|---|---|
| PDF `Paragraph` | reportlab parses XML: `<x>` is markup, `&` starts an entity | escape `&`, `<`, `>` **once**, on the value as it is printed | BR11.16 |
| CSV cell | a spreadsheet executes `=`, `+`, `-`, `@`, tab, CR | `neutralise_for_export` prefixes `'` — imported from `core/csv_safety.py`, not copied | BR11.11 |
| Log line | permanence, and grep-ability | never the value; a section name and a count | BR11.13 |

A single shared "sanitise" step would put `&amp;` in the CSV, a `'` inside the PDF, and an
escaped value in a log that should hold neither. The **shared thing is the fact**; the
treatment belongs to the renderer.

```python
# services/reports/render_pdf.py — the only place a string meets Paragraph
def _p(text: str, style) -> Paragraph:
    return Paragraph(html.escape(text), style)   # once

# services/reports/render_csv.py — the only place a string meets a cell
def _cell(fact):
    # A number stays a number: neutralise_for_export stringifies, and a trend
    # delta of -12.5 would become the text "'-12.5" (BR11.11).
    return neutralise_for_export(fact.value) if isinstance(fact.value, str) else fact.value
```

**The corollary the rule needs:** a plain `Table` cell is drawn literally by reportlab —
it truncates at the frame edge rather than parsing XML — so escaping is required only for
the `Paragraph` path. Every long cell (theme title, action, evidence) is a `Paragraph`, and
the short numeric cells are plain strings, so the escaper covers exactly what is parsed.

Two consequences the tests assert: a theme titled `reply to <support@example.com> please`
prints character for character in both formats, and `<b>unclosed` still produces a `200`.

## The role gate

```python
session = resolve_session(request, db)          # 401 / 403, no data read
assert_role(session, ("owner", "admin", "member"), "read reports")
```

The tuple is written out even though it admits every role today. That is the point: a
fourth role added later is refused by default, and the test asserts the call site rather
than the outcome.

## Tenancy

Every read goes through `core/scope.py`. The only exceptions are the ones NFR-S12 of U3
already names: the session bootstrap (memberships by `user_id`, workspaces by id) and the
run row U1 resolves inside its own scoped read. This Unit adds no unscoped query — the
count and the two date reads all pass through `scope(...)`.

## Headers

| Header | Value | Why |
|---|---|---|
| `Content-Type` | `application/pdf` / `text/csv; charset=utf-8` | declared, so no browser sniffs |
| `Content-Disposition` | `attachment; filename="<slug>-report-<run8>-<YYYY-MM-DD>.<ext>"` | the slug is reduced to `[a-z0-9-]`; `run8` is the run id's first eight hex characters with every non-hex character removed |
| `Cache-Control` | `no-store` | a cached report is a stale report, and possibly another tenant's |
| `X-Content-Type-Options` | `nosniff` | the file is generated, never served from a path |

The filename compositor lives in one function, and both formats call it, so the two
documents cannot drift into the same name.

## What a refusal may say

`{"detail": {"code", "message", "field"}}`. Messages name the caller's own role, or the
header they omitted — never a workspace id, a membership id, a person, or the value they
typed. The confirmation experiments U3 ran apply here unchanged: a 403 body is a function of
the caller, not of the target.

`unauthenticated` carries no `field` (it is a class of message, not a field), and the tests
assert the key set per path rather than assuming one shape.

## What the report deliberately hands out

Themes, counts, figures, ids, slugs, dates — and no record text, no name, no email, no
address (BR11.5). That is what makes a report safe to email onward, and it is why NFR4's
"only masked text leaves" clause is not claimed here: nothing a customer wrote leaves at all.

## Accepted risks

| Risk | Residual control |
|---|---|
| A substituted glyph hides a character | U+FFFD is visible; the count is logged per section |
| The `'` is visible in a CSV cell | The round-trip test proves it is the only change |
| A person can screenshot a report | Nothing in v1 can stop that; the exposure is themes, not customers |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.7 | NFR-S1 |
| NFR12.8 | NFR-S2 |
| NFR12.9 | NFR-S3 |
| NFR12.10 | NFR-S4 |
| NFR12.11 | NFR-S5 |
| NFR12.12 | NFR-S6 |
| NFR12.13 | NFR-S7 |
| NFR12.14 | NFR-S8 |
| NFR12.15 | NFR-S9 |
