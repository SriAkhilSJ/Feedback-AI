# Observability Requirements — u4-reports

**Upstream:** `functional-design/functional-spec.md` (WF10, WF11, failure paths),
`functional-design/rules.md` (BR11.13, BR11.14, BR11.15),
`inception/requirements-analysis/requirements.md` (NFR4, NFR9),
`aidlc/spaces/default/memory/team.md` (Deployment > Post-deploy verification).

Two events are worth a line: **a report was produced** (which run, which format, how big) and
**a report failed** (where). Nothing else is logged, and no line ever quotes the document.

| ID | Requirement | Target | Why |
|---|---|---|---|
| NFR12.30 | One line per outcome, at a fixed shape | `[report] outcome=rendered workspace=ws-… role=member format=pdf run=run-… facts=184 bytes=142311 ms=2140 at=<ISO8601 Z>`; `outcome=refused workspace=… role=… format=csv reason=no_run at=…`; `outcome=failed workspace=… role=… format=pdf reason=render\|stream at=…`; `outcome=degraded workspace=… role=… format=csv reason=count at=…` (a metadata read failed and the section printed `n/a`); `outcome=denied workspace=… role=… at=…` | `facts` and `bytes` turn "the reports got slow" into a measurement, and `run` is what an operator needs to reproduce one |
| NFR12.31 | The glyph-substitution line names a section and a count, never a character | `[report] outcome=glyphs section=3 count=2 at=…` | A substituted character may be the only copy of what a customer wrote; a log is permanent |
| NFR12.32 | A failure names its type, not its row | `reason=` carries a fixed token (`render`, `count`, `no_run`) or `type(exc).__name__`; the message is redacted; no traceback for a database error | A reportlab or PostgREST error can quote the content that caused it |
| NFR12.33 | The vocabulary is fixed and greppable | Keys exactly `outcome`, `workspace`, `role`, `format`, `run`, `facts`, `bytes`, `ms`, `reason`, `section`, `count`, `at` — no prose, no free-form suffix, values unquoted | "Which reports failed last week" must be a search, not an act of reading |
| NFR12.34 | No new instrumentation, and `/health` is unchanged | Log fields only; no metrics client, no tracer, no dashboard; `/health` gains no field from this Unit | `/health` already answers "can this instance serve"; a report needs no setting to work, so it has nothing to report there |
| NFR12.35 | An operator can answer the operational questions from the lines alone | Is anyone downloading? How big are the documents? Is a workspace hitting the theme ceiling? Did a render fail, and before or after the first byte? | That list is the acceptance test for the log design |

## What an operator can answer

| Question | Answered by |
|---|---|
| Are reports used at all, and how big do they get? | `outcome=rendered` with `facts` and `bytes` |
| Is one workspace's report unusually large? | the same line's `facts`, per `workspace` |
| Is someone being refused, and why? | `outcome=denied` (role) versus `outcome=refused reason=no_run` (nothing to report yet) |
| Did a download fail, and did the browser get a file? | `outcome=failed reason=render` after a 200 has started is a broken download; `reason=count` never started one |
| Is a font silently replacing characters, and where? | `outcome=glyphs section=N count=M` |
| How slow is a render getting? | `ms=` on the rendered line, over time |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.30 | NFR-O1 |
| NFR12.31 | NFR-O2 |
| NFR12.32 | NFR-O3 |
| NFR12.33 | NFR-O4 |
| NFR12.34 | NFR-O5 |
| NFR12.35 | NFR-O6 |

## Sources

- NFR4 (no personal data in logs) and NFR9 (`/health` proves something) from requirements.md.
- The line shapes and field vocabulary follow U3's `[export]` / `[delete]` lines, so an
  operator greps one product, not two dialects.
- The redaction precedent in `backend/app/core/redaction.py`.
