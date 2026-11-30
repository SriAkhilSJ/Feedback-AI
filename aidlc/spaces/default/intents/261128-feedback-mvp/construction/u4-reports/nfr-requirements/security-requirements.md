# Security Requirements — u4-reports

**Upstream:** `functional-design/functional-spec.md` (WF10, WF11, "Who may read a report"),
`functional-design/rules.md` (BR11.1, BR11.5, BR11.13, BR11.14, BR11.16),
`inception/requirements-analysis/requirements.md` (FR6.1, FR6.2, NFR1, NFR2, NFR4),
`inception/contract-design/contract-summary.md` (C4, C7).

The report is the product's **boundary surface**: it is the one thing a business hands to
someone who is not signed in — a manager, a client, a board pack. So the risks are not the
same as the records export's. The export's risk is handing too much data to the wrong role.
The report's risk is the opposite: it is *meant* to leave, so its own text must be safe to
open and it must say what it is not.

| ID | Requirement | Target | Threat it answers | Verified by |
|---|---|---|---|---|
| NFR12.7 | The route resolves the session before it resolves a run | No token → `401`; a caller in no workspace, or naming one they do not belong to, → `403`; **no read of the workspace's data (records, runs, analysis) happens before the refusal** — the session's own two membership/workpace reads are the bootstrap NFR-S12 names and cannot be avoided | A stranger reading a business's whole narrative | Contract tests per route with no token, a malformed token and an expired token, each asserting `401` and, with a recording double, zero table reads |
| NFR12.8 | Every member role may read a report, and the grant is a set, not a default | `assert_role(session, ("owner", "admin", "member"), "read reports")` — the call exists so a fourth role cannot inherit it silently | A future role reading reports because nobody wrote the rule down | A test asserting the tuple, and that a role absent from it is refused — the assertion is about the call site, not about today's three roles |
| NFR12.9 | A report contains no record text, no name, no email and no address | The PDF and the CSV carry themes, counts, figures, ids, slugs and dates only. A fixture whose record text **is** an email address and whose name column is a person's name must not put either in either file | A report emailed onward is a permanent copy of text a customer wrote to the business, not to the manager's client | A fixture-based test that rebuilds both formats and asserts the marker strings appear in neither, at any page or row |
| NFR12.10 | A 403 body reflects nothing the caller typed and names no one | Body is exactly `{"detail": {code, message, field}}` — the product's one envelope — and the message names the header, never a workspace id or a person | An error message that turns a refusal into a directory | For each refused path, assert the key set and that the body matches no id pattern (`(ws\|mem\|fb\|run\|thm)-[0-9a-f]{6,}`) and contains no `@` |
| NFR12.11 | Customer-derived text cannot execute in a spreadsheet, and cannot become markup in the PDF | CSV: every text cell passes `core/csv_safety.neutralise_for_export`. PDF: every string handed to a `Paragraph` passes one escaper (`&`, `<`, `>`, once). The shared fact is never escaped | A theme titled `=HYPERLINK("http://evil","click")` opened in Excel; a theme titled `<b>unclosed` killing or corrupting the PDF | Both halves asserted over one corpus. **CSV**: parse it and assert no cell begins with a formula leader, and that no cell contains `&amp;`. **PDF**: assert on the two things a test can see without a new dependency — that the 200 arrives (so no `ValueError` escaped the parser) and that the composer's rendered strings contain the escaped form (`&lt;support@example.com&gt;`); text extraction from the produced PDF is **deferred**, because it needs a parser (`pypdf`) this Unit will not add to the runtime requirements, and it is recorded as such rather than implied |
| NFR12.12 | The response headers cannot be injected, and nothing is cached | `Content-Type` as declared; `Content-Disposition: attachment; filename="<slug>-report-<run8>-<YYYY-MM-DD>.<ext>"`, where the slug is reduced to `[a-z0-9-]` by the same function U3's export uses and `run8` is the first eight hex characters of the run id with every non-hex character removed; `Cache-Control: no-store`; `X-Content-Type-Options: nosniff` | A workspace name containing `"` or CR/LF becoming response splitting; a proxy serving one business's report to another | A workspace created with `"`, `\r`, `\n` and `;` in its name: assert the header block carries no CR or LF beyond the terminator and the filename matches `^[a-z0-9-]+-report-[0-9a-f]{8}-\d{4}-\d{2}-\d{2}\.(pdf\|csv)$`; assert the other three headers by exact value |
| NFR12.13 | No personal data reaches a log line, including the substitution counter | No theme title, record text, name, email, address or token in any line this Unit writes; the glyph-substitution line carries a section name and a count | A log is a permanent, widely-readable copy of what the report is allowed to hand out once | A fixture whose theme title is an email address: capture `app.*` at `DEBUG` across a successful render, a substitution and a 500, then assert neither the marker nor the token appears |
| NFR12.14 | A failed render is refused, never served as an empty or partial document | `500 report_render_failed` with a redacted cause; no 200 with zero bytes; no truncated file; no substitute document | A broken report that looks like a business with no complaints | A render that raises mid-composition: assert `500`, the named code, `Content-Length` absent or zero, and a log line with the run id and the exception type only |
| NFR12.15 | The report is read-only, and every statement is tenancy-scoped | The route issues no `INSERT`, `UPDATE`, `upsert` or `DELETE`; every read goes through `core/scope.py` except the session bootstrap NFR-S12 names | A "read" endpoint that can be nudged into a write; a cross-tenant read with no second fence | A double whose write methods raise, and a recording double asserting every statement carries `workspace_id = <session workspace>` apart from the documented bootstrap |

## What the report deliberately does not claim

NFR4's second clause — *only masked text leaves the system* — is about the **analysis call**,
not about a document a business chooses to produce from its own data. A report with `[email]`
where the customer wrote their address would be useless, and the dashboard already shows the
unmasked text to the same authorised people. What this Unit promises instead is stronger and
narrower: **no record text at all** leaves in a report (NFR12.9), so the masking question does
not arise. Saying that plainly is the difference between a scope and an omission.

## The escaping rule, in one place

Three surfaces read customer-derived strings: the PDF, the CSV, and the log. Each gets its own
treatment, and they are not interchangeable:

| Surface | Treatment | Rule |
|---|---|---|
| PDF (`Paragraph`) | escape `&`, `<`, `>` once, at the point of printing | BR11.16 |
| CSV cell | `neutralise_for_export` (prefix `'` on a formula leader) | BR11.11 |
| Log line | never the string; a section name and a count at most | BR11.13, NFR12.13 |

A single "sanitise everything once" step would be wrong on all three: it would put `&amp;` in
the CSV, a leading `'` inside the PDF, and an escaped value in a log that should hold neither.

## Accepted risks, stated

| Risk | Why it is accepted | Residual control |
|---|---|---|
| A person who can read a report can screenshot it | That is what a report is for; DRM is not a v1 capability and would not stop a screenshot | The report carries no record text (NFR12.9), so the exposure is themes, not customers |
| A substituted glyph hides a character | A font that cannot draw Tamil cannot draw it; the alternative is a failed download | U+FFFD is visible, and the substitution is counted per section (BR11.13) |
| The apostrophe is visible in a CSV cell (`'=SUM`) | The same trade U3 made: a visible alteration is honest, and the round-trip test proves it is the only change | NFR12.11's corpus test |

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

## Sources

- FR6.1, FR6.2 and NFR4 from `inception/requirements-analysis/requirements.md`.
- `assert_role` and the session's single refusal message from `backend/app/core/session.py`.
- `neutralise_for_export` from `backend/app/core/csv_safety.py` (U3 moved it there; this Unit
  imports it rather than copying it).
- `reportlab`'s `Paragraph` XML parsing, measured on 5.1.0 in the functional-design review.
