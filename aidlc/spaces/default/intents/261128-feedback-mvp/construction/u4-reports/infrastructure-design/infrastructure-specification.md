# Infrastructure Specification — u4-reports

**Upstream:** `../nfr-design/performance-design.md`, `security-design.md`,
`scalability-design.md`, `reliability-design.md`, `observability-design.md`,
`logical-components.md`, `../functional-design/functional-spec.md`,
`inception/domain-design/components.md`, `inception/contract-design/contract-summary.md`,
`aidlc/spaces/default/memory/team.md` (Deployment).

## No new infrastructure. This Unit is a route in a service that already runs.

| Tier | What | Where | Change from U3 |
|---|---|---|---|
| SPA | React build from `frontend/` | Vercel | none — U5 adds the buttons |
| API | FastAPI, one Uvicorn worker | Render free web service (`render.yaml`, `rootDir: backend`) | **two routes** and one new import (`reportlab`) in the existing image |
| Data | Postgres + Auth | Supabase | **none** — this Unit writes nothing and adds no table, index or policy |

The `reportlab` wheel is the only artefact that changes what is deployed: it is pure Python,
installs from PyPI with no system package, and adds ~15 MB to the image. Its `Vera` faces
ship inside the wheel, so no font is committed and nothing is downloaded at build time.

## The three runtime facts this Unit must be sized against

| Fact | Value | Consequence |
|---|---|---|
| The process is 512 MB, one worker | Render free | one render at a time per worker; a 500-theme document peaks at ~6.8 MB, so the headroom is real, not theoretical |
| The instance sleeps after 15 minutes | Render free | a download after a nap takes ~30 s before the first byte; the client waits 60 s (D2) |
| `reportlab` is imported when the module loads | ~0.3 s on a cold process | it is imported at module scope in `render_pdf.py`, so the cost is paid once per process, not once per download |

## Configuration

**None added.** The route needs no setting of its own:

| Value | Source | Why it is not new |
|---|---|---|
| the report's theme threshold | `settings.THEME_MIN_MENTIONS` | the dashboard's own value; the report must print the same number the screen uses |
| the PDF's page size and margins | constants in `render_pdf.py` | A4 portrait, 18 mm — a design decision, not a deployment knob |
| the CSV's encoding | constant (`utf-8-sig`) | the same choice U3 made for its export |

`/health` gains no field (NFR12.34): no missing setting can make this route dead, so there is
nothing for the health check to report.

## Deployment path

A merge to `main` redeploys the Render Blueprint and rebuilds the SPA. This Unit needs one
thing from that path that U3 did not: a **post-deploy smoke step that downloads a report**
against a workspace with a completed run, because a `reportlab` import failure or a missing
font only shows up when a document is actually rendered.

## Access and secrets

Unchanged. `SUPABASE_URL` / `SUPABASE_SERVICE_ROLE_KEY` are already in the Render
environment; this Unit reads nothing new and holds no credential of its own. No key is
logged, and no key is needed for the render.

## Rollback

Revert the commit. Nothing this Unit adds is stateful: no table, no migration, no stored
file, so a revert removes two routes and an import and leaves every existing feature intact.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.1 | NFR-P1 |
| NFR12.20 | NFR-RL5 |
| NFR12.34 | NFR-O5 |

## Sources

- `render.yaml` and `aidlc/spaces/default/memory/team.md` > Deployment for the topology,
  the free-tier limits and the merge-to-production rule.
- `backend/requirements.txt` for the `reportlab>=4.1.0` pin.
- `backend/app/main.py` for the router registration point the two routes join.
