# Infrastructure Specification — u5-web-client

**Upstream:** `../nfr-design/performance-design.md`, `security-design.md`,
`scalability-design.md`, `reliability-design.md`, `observability-design.md`,
`logical-components.md`, `../functional-design/functional-spec.md`,
`inception/domain-design/components.md`, `aidlc/spaces/default/memory/team.md` (Deployment).

## The SPA is static files on a CDN. Nothing else is deployed.

| Tier | What | Where | Change from U4 |
|---|---|---|---|
| SPA | `vite build` output from `frontend/dist` | Vercel, with the SPA rewrite in `frontend/vercel.json` | the whole app: routes, primitives, the report panel |
| API | FastAPI on Render free | unchanged | none |
| Data | Supabase | unchanged | none |

No server, no edge function, no environment beyond `VITE_` variables. The build is
`npm ci && npm run build`; the output is static.

## The three environment facts that shape this Unit

| Fact | Value | Consequence |
|---|---|---|
| Vercel serves static files | no server runtime | every authenticated request goes to the Render API; the client holds no secret |
| The API sleeps after 15 minutes | Render free | a cold first load shows the 5 s sentence and gives up at 30 s (NFR13.21) |
| The entry chunk is the product's first impression | today 392 KB gzip | the 3D landing moves to its own lazy chunk (NFR13.6) |

## Configuration

| Variable | Where | Why |
|---|---|---|
| `VITE_API_BASE_URL` | Vercel project settings, `frontend/.env.example` documented | must equal `<api-host>/api`; the two-host coupling `team.md` names |
| `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` | Vercel project settings | the publishable key only — never the service role (NFR13.8) |

Nothing else. No feature flag, no analytics key, no third-party origin.

## Routing

`frontend/vercel.json` rewrites every path to `index.html`, so `/dashboard`, `/team` and
`/f/:slug` reach the SPA rather than a 404. Assets keep their own paths and their own cache
headers; `index.html` is `no-cache` so a deploy is visible on the next load.

## Build and deploy

```
npm ci
npm run lint          # oxlint, the two rules the team opted into
npm run test:coverage # vitest, 80% lines and functions — NEW in this Unit
npm run build         # vite build, with the per-chunk size assertion — NEW in this Unit
```

A merge to `main` redeploys Vercel and Render. The frontend and backend deploy from the same
commit, which is why the two-host coupling in `team.md` matters: a new API route needs its
frontend caller in the same merge, and vice versa.

## Rollback

Revert the commit; Vercel rebuilds the previous `dist`. Nothing in the SPA is stateful — no
server state, no stored file, no migration — so a revert is complete.

## What this Unit adds to the image and the bill

| Addition | Cost |
|---|---|
| The four test packages (dev-only) | build minutes, not runtime bytes |
| The 3D scene in its own chunk | one extra request on `/` for a signed-out visitor only |
| Nothing at runtime | the SPA is static |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.1 | NFR-P1 |
| NFR13.8 | NFR-S2 |
| NFR13.15 | NFR-S9 |
| NFR13.26 | NFR-SC3 |

## Sources

- `frontend/vercel.json`, `frontend/package.json`, `render.yaml` as they exist.
- `team.md` > Deployment: the merge-to-production rule and the two-host coupling.
