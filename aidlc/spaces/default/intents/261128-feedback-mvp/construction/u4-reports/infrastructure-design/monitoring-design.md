# Monitoring Design — u4-reports

**Upstream:** `../nfr-design/observability-design.md` (NFR12.30–12.35),
`../nfr-design/reliability-design.md`, `infrastructure-specification.md`,
`aidlc/spaces/default/memory/team.md` (Deployment > Post-deploy verification).

## What is watched, and with what

There is no Prometheus, no tracer and no dashboard on this tier. The monitoring is: the
host's log stream, and `/health`. That is enough for two routes that compose a document.

| Signal | Where it comes from | What it answers |
|---|---|---|
| `[report] outcome=rendered` with `facts`, `bytes`, `ms` | the route and the CSV generator | is the document used, how big is it, is it getting slower |
| `outcome=degraded reason=count` | the route | is a metadata read failing while the document still ships |
| `outcome=refused reason=no_run` | the route | are people downloading before running an analysis |
| `outcome=denied` | the route | is a role or the multi-workspace header the problem |
| `outcome=failed reason=render\|stream` | the route / the generator | did a download break, and did the person get a file |
| `outcome=glyphs section=N count=M` | the renderer | is the font covering this workspace's language |
| `GET /health` → 200 `{"status":"healthy","database_connected":true}` | U1's existing check | can this instance serve at all |

## The one new post-deploy step

Render's free instance starts cold, and a `reportlab` import failure or a missing face is
invisible until a document is rendered. So the post-deploy check for this Unit adds one
step after `/health`:

```
1. GET /health                       → 200, database_connected true
2. sign in, pick a workspace with a completed run
3. GET /api/reports/pdf              → 200, content-type application/pdf, body starts with %PDF
4. GET /api/reports/csv              → 200, text/csv, first line is the header row
```

A `200` on `/health` is not evidence that a PDF can be produced; only a produced PDF is.

## What to do with each line

| Line | Action |
|---|---|
| `outcome=failed reason=render` | a code defect or a reportlab upgrade broke the document; check the deploy |
| `outcome=failed reason=stream` | the person got a partial file; check the log for the section that raised |
| `outcome=degraded reason=count` | the count read is failing — check the database, not this route |
| `outcome=glyphs` with a rising `count` | a workspace writes in a script Vera does not cover; the document is still correct, the characters are visibly replaced |
| `ms=` climbing with `facts` flat | a render regression; compare against NFR12.1's 10 s target |

## Alarms

**None configured, deliberately.** A free tier with no alerting channel would grow a
monitor nobody reads. The signals above are searchable in the host's log view, and the
person runs the post-deploy check by hand — which is the same posture the rest of this
product takes (U1, U2, U3).

If an alert channel ever exists, the two thresholds are already stated: `failed` in more
than 1% of downloads, and `ms` above 10 s at p95 (NFR12.1).

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.30 | NFR-O1 |
| NFR12.32 | NFR-O3 |
| NFR12.34 | NFR-O5 |
| NFR12.35 | NFR-O6 |

## Sources

- The line shapes from `../nfr-design/observability-design.md`, which follows U3's
  `[export]`/`[delete]` grammar.
- `render.yaml`'s `healthCheckPath: /health` and `aidlc/spaces/default/memory/team.md` >
  Deployment > Post-deploy verification.
