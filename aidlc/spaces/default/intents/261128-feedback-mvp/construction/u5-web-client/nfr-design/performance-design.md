# Performance Design — u5-web-client

**Upstream:** `../nfr-requirements/performance-requirements.md` (NFR13.1–13.6, 13.45, 13.46),
`../functional-design/functional-spec.md`, `../functional-design/frontend-components.md`,
`inception/contract-design/contract-summary.md` (C1),
`aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/technology-stack.md`.

## What is on the entry path today, and what must leave it

Measured on this repository's current build: **1,578,509 B raw ≈ 392 KB gzip**, and the cause
is not the app — it is `three` + `drei` reaching the entry through
`Landing.jsx → Canvas3D.jsx`. Six screens of React Router and Tailwind cost a fraction of that.

| Chunk | Contents | Budget (gzip) | Why |
|---|---|---|---|
| `index` | shell, router, six screens, the API client | **≤ 200 KB** | a signed-in person needs this and nothing else |
| `landing` | the 3D scene, `lazy()`-loaded on `/` | ≤ 450 KB | a stranger's first impression may cost more, but only on that route |
| `report` | the download panel and its states | ≤ 60 KB | reached from one button |
| `public` | the unauthenticated form | ≤ 40 KB | must load on a phone over 3G |

The rule is one sentence: **a signed-in person never downloads the 3D scene.** The build
asserts it per chunk rather than on a total, because a total lets one route hide behind another.

Three changes, in order, because `manualChunks` alone cannot help while the import is static:

```jsx
// 1. App.jsx: the route, not the component, is imported lazily
const Landing = lazy(() => import("./pages/Landing"));

// 2. Landing.jsx: the scene leaves the route's own module graph
const Canvas3D = lazy(() => import("../components/Canvas3D"));

// 3. vite.config.js: name the whole 3D stack, drei included
build: { rollupOptions: { output: { manualChunks: {
  landing: ["three", "@react-three/fiber", "@react-three/drei"],
} } } }
```

Without steps 1 and 2 the chunk boundary is never reached — `Landing.jsx:22` imports
`Canvas3D` statically today, and `App.jsx` imports `Landing` the same way — so the entry keeps
the whole scene however the chunk is named.

## The five states, and why they are a performance decision

A state machine is not usually a performance topic. Here it is: the cheapest render is the one
that does not happen twice. Each screen computes **one** state (`loading | error | empty |
partial | populated`) before rendering, and the populated branch is the only one that maps rows.
There is no render of stale data followed by a render of fresh data — that double pass is what
makes a dashboard flicker, and it is also the double pass BR12.14 forbids during a run.

## Long lists

| List | Source | Bound | Mechanism |
|---|---|---|---|
| Feedback records | one API page (50, max 200) | ≤ 200 rows, ≤ ~300 DOM nodes | paging; the client never fetches all |
| Themes (loved, complaints) | all of them, because FR4.6 forbids a cut | ≤ ~300 DOM nodes | a scroll window over the array; the array is never truncated |
| Recommendations, trends | same as themes | the same window | the same component |
| Per-file table (report screen) | the run's files | tens | plain table |

The window is the answer to "render everything, bound the DOM": it renders the visible slice
plus a small overscan, and the scrollbar reflects the full array. That is how NFR13.5 and
NFR13.25 stop contradicting each other.

## Timing, in the order a person meets it

| Moment | Target | Mechanism |
|---|---|---|
| First paint | ≤ 1.5 s warm | entry chunk ≤ 200 KB, no blocking font, shell skeleton |
| Data arrives | ≤ 3 s warm | one fetch per screen, no waterfall: the dashboard payload carries everything |
| Cold API | sentence at 5 s | a timer on the pending request, not a spinner forever |
| Give up | 30 s read, 60 s report | `AbortController` with a per-call timeout |
| A run streaming | progress every 5 s | BR12.13's interval; the panels are unmounted while it runs |

## What is measured, and how

| Claim | Tool | In CI |
|---|---|---|
| Entry chunk ≤ 200 KB gzip | `vite build` + a size assertion script | yes |
| No route chunk above its budget | the same script | yes |
| 200 feedback rows, 500 themes ≤ 200 ms scripting | `vitest` benchmark (`performance.now`) | yes, with a generous ceiling |
| LCP and contrast | `playwright` + `@axe-core/playwright` | yes, on the walkthrough |
| Screens hold height across states | `playwright` bounding-box check | yes |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.1 | NFR-P1 |
| NFR13.2 | NFR-P2 |
| NFR13.4 | NFR-P4 |
| NFR13.5 | NFR-P5 |
| NFR13.6 | NFR-P6 |
