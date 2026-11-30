# Tech Stack Decisions — u5-web-client

**Upstream:** `../functional-design/functional-spec.md`, `../functional-design/frontend-components.md`,
`inception/contract-design/contract-summary.md` (C1–C4, C9),
`aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/technology-stack.md`,
`aidlc/spaces/default/memory/team.md` (Code Style, Testing Posture).

| ID | Decision | Choice | Alternatives rejected | Why |
|---|---|---|---|---|
| TS-U5-1 | Framework and language | Vite + React 18, plain `.jsx` — no TypeScript, no Next.js | Next.js (SSR this product does not need, and a second deployment model); TypeScript (the delivery stack is fixed and a migration is not in v1) | The repository is already Vite + React and `team.md` names it; a rewrite would be the deliverable instead of the product |
| TS-U5-2 | Styling | Tailwind utility classes with the existing `brand`/`navy` palette and `glass`/`premium`/`glow` shadows | CSS modules, styled-components, a second CSS framework | `tailwind.config.js` already holds the design tokens; a second system would fork them |
| TS-U5-3 | Routing | `react-router-dom`, with route-level `lazy()` chunks | A hand-rolled history router | NFR13.26 needs code splitting per route, and one dependency already in the tree does it |
| TS-U5-4 | Server state | A small `useFetch`-style hook per screen, with the five states as an explicit union | React Query / SWR (a dependency for caching this product deliberately does not do); a global store (nothing is shared across screens except the session) | The product refuses to cache (NFR13.22), so a cache library would be a liability |
| TS-U5-5 | Session and tenant | The existing Supabase session client, wrapped in the current `SessionBoot` context; the tenant switch stays | A second auth client; storing a token in `localStorage` | The session is already resolved this way, and NFR13.7 forbids a second place for the token |
| TS-U5-6 | Charts | None. Bars and tables in CSS and DOM | Recharts / Chart.js | 100 KB for six bars, and NFR13.27 refuses it |
| TS-U5-7 | Icons and type | Inline SVG; the type scale in `rem` from the design tokens | An icon font; a webfont from a third party | An icon font is a request and a licence; a third-party font is a beacon (NFR13.31) |
| TS-U5-8 | Test runner | **Add** `vitest`, `@testing-library/react`, `jsdom` and `playwright` as dev dependencies — none of the four is installed today (`frontend/package.json` has no test script and no runner) | Jest (a second transform pipeline next to Vite); no runner (the current state, and the reason the coverage floor cannot be met) | This Unit is the one that must close A-11; the runner has to be the one Vite already understands, and it has to be added here rather than assumed |
| TS-U5-9 | The build's contract | `vite build` with a size assertion; `vercel.json`'s SPA rewrite; source maps off in production | A custom bundler config | NFR13.6 and NFR13.15 make the existing build a gate rather than a warning |
| TS-U5-10 | Dependencies added | **Runtime: none.** `react-router-dom` is already present. **Dev-only: four** — `vitest`, `@testing-library/react`, `jsdom`, `playwright` — all added by this Unit, because a coverage floor with no runner is a promise nobody can keep | Any runtime dependency for charts, state, HTTP or dates | Every runtime dependency is a supply-chain path; the test tooling is the one addition this Unit must make |

## What this Unit deliberately does not add

- **No TypeScript.** `team.md` fixes plain JSX; a partial migration would be worse than none.
- **No component library.** The design tokens and six screens do not need one, and a library
  would import a second visual language.
- **No analytics, no error tracker.** NFR13.31.
- **No service worker.** No offline claim, no cache invalidation problem.

## The one addition that is not a screen

`vitest` is a *testing* dependency, and it is the only way the 80% whole-repository coverage
floor can ever be met — the backend has been at ~94% for three units while the frontend
contributed nothing. Adding it here, with the components it tests, is the honest reading of
`team.md`'s testing posture rather than a new preference.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.35 | TS-U5-1 |
| NFR13.36 | TS-U5-2 |
| NFR13.37 | TS-U5-3 |
| NFR13.38 | TS-U5-4 |
| NFR13.39 | TS-U5-5 |
| NFR13.40 | TS-U5-6 |
| NFR13.41 | TS-U5-7 |
| NFR13.42 | TS-U5-8 |
| NFR13.43 | TS-U5-9 |
| NFR13.44 | TS-U5-10 |

## Sources

- `frontend/package.json`, `tailwind.config.js`, `frontend/vercel.json` as they exist.
- `team.md` > Code Style (JavaScript, no TypeScript) and > Testing Posture (vitest, playwright).
- The current `vite build` chunk warning and the absent test runner (U1's A-11).
