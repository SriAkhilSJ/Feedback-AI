# Observability Design — u4-reports

**Upstream:** `../nfr-requirements/observability-requirements.md` (NFR12.30–12.35),
`../functional-design/functional-spec.md` (WF10, WF11, failure paths),
`../functional-design/rules.md` (BR11.13, BR11.14, BR11.15),
`inception/requirements-analysis/requirements.md` (NFR4, NFR9),
`aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/technology-stack.md`.

## The lines, exactly

```
INFO app.routes.reports  [report] outcome=rendered workspace=ws-3f9a2c81b4e7 role=member format=pdf run=run-1a2b3c4d facts=184 bytes=142311 ms=2140 at=2026-11-29T09:52:11Z
INFO app.routes.reports  [report] outcome=degraded workspace=ws-3f9a2c81b4e7 role=owner format=csv reason=count at=2026-11-29T09:52:11Z
INFO app.routes.reports  [report] outcome=refused  workspace=ws-3f9a2c81b4e7 role=admin format=pdf reason=no_run at=2026-11-29T09:52:11Z
INFO app.routes.reports  [report] outcome=denied   workspace=ws-3f9a2c81b4e7 role=member at=2026-11-29T09:52:11Z
INFO app.routes.reports  [report] outcome=failed   workspace=ws-3f9a2c81b4e7 role=owner format=pdf reason=render at=2026-11-29T09:52:11Z
INFO app.routes.reports  [report] outcome=glyphs   section=3 count=2 at=2026-11-29T09:52:11Z
```

Five outcomes, one vocabulary, and the same `outcome=`/`reason=` grammar U3's `[export]` and
`[delete]` lines use — so an operator greps one product, not two dialects.

## Where each line is written

| Outcome | Written by | When |
|---|---|---|
| `rendered` | the route for the PDF, the CSV generator's own last line for the CSV | once per successful download. For the streamed CSV, `bytes` and `ms` are filled by the generator (as U3's export does), so a download emits one line, never two |
| `degraded` | the route, when a metadata read failed and the document was still produced | before the response |
| `refused` | the route, when `runId is None` | before any composition |
| `denied` | the route, in a `try` around `resolve_session` **and** `assert_role` | before any read of workspace data; the line carries the format, never the caller's role, because a caller refused by `resolve_session` has no role to name |
| `failed` | the route for a `500`, the stream for a truncated CSV (`reason=stream`) | before or during the response |
| `glyphs` | the renderer, once per section that substituted | during composition |

## What is never in a line

No theme title, no record text, no name, no email, no address, no token, no exception
message. A reportlab or PostgREST error can quote the content that caused it, so `reason=`
carries a fixed token (`render`, `count`, `no_run`, `stream`) or `type(exc).__name__`, and
the message goes through `core/redaction.py` when it reaches a body.

At `DEBUG`, the test captures every `app.*` record for a successful render, a substitution
and a `500`, and asserts that a marker string used as a theme title appears in none of them.

## The substitution counter

```python
substituted = _count_unrenderable(section_label, texts)   # per section, per render
if substituted:
    logger.info("[report] outcome=glyphs section=%s count=%d at=%s", label, substituted, at_now())
```

The character itself is never logged: it may be the only copy of what a customer wrote. The
count is enough to tell an operator "the font is not covering this workspace's language",
which is the only decision the line has to support.

## What an operator can answer

| Question | Line |
|---|---|
| Are reports used, and how big do they get? | `outcome=rendered` with `facts` and `bytes` |
| Is one workspace's document unusually large? | the same line's `facts`, per `workspace` |
| Is someone refused, and why? | `outcome=denied` (role) vs `outcome=refused reason=no_run` |
| Did a download fail, and did the person get a file? | `reason=render` (no file) vs `reason=stream` (partial file) |
| Is a font replacing characters, and where? | `outcome=glyphs section=N count=M` |
| Is the document degrading silently? | `outcome=degraded reason=count` |
| Is a render getting slower? | `ms=` over time |

## No new instrumentation

Log fields only. No metrics client, no tracer, no dashboard, and `/health` gains nothing:
unlike U2's salt, no setting can make this route dead, so there is nothing to report there.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.30 | NFR-O1 |
| NFR12.31 | NFR-O2 |
| NFR12.32 | NFR-O3 |
| NFR12.33 | NFR-O4 |
| NFR12.34 | NFR-O5 |
| NFR12.35 | NFR-O6 |
