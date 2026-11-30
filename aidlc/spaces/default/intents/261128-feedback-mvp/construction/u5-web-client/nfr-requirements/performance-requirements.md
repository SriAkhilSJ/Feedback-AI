# Performance Requirements — u5-web-client

**Upstream:** `../functional-design/functional-spec.md` (S1–S7, the five states),
`../functional-design/frontend-components.md`, `inception/requirements-analysis/requirements.md`
(NFR3, NFR5), `inception/contract-design/contract-summary.md` (C1–C4),
`aidlc/spaces/default/codekb/AI-Feedback-Intelligence-System/technology-stack.md`,
`aidlc/spaces/default/memory/team.md` (Deployment > Runtime limits).

The SPA is one bundle on a CDN and one API call away from a free Render instance that sleeps.
Three numbers decide whether it feels like a product: how fast the shell paints, how long a
screen waits for data, and whether the long screens (feedback, dashboard) stay responsive at
the record counts this product actually reaches.

| ID | Requirement | Target | Why this number | How it is measured |
|---|---|---|---|---|
| NFR13.1 | The shell paints before any data arrives | First contentful paint ≤ 1.5 s on a warm CDN, ≤ 2.5 s cold; the shell renders a skeleton, never a blank page | The bundle is small and static-hosting is fast; 1.5 s is the point where a person still believes the app started | Lighthouse in CI (budget assertion), plus a Playwright timing check in the walkthrough |
| NFR13.2 | A route renders its five states without layout jump | Every screen's loading, error, empty, partial and populated states keep the same container height within 8 px | A dashboard that jumps when data lands is the most common "AI slop" tell, and it moves the button the person was about to press | A Playwright check that measures the container before and after the fetch on the dashboard and feedback screens |
| NFR13.3 | A screen's data arrives within the API's own budget | Dashboard and feedback render inside 3 s p95 on a warm API; a cold start shows the cold-start sentence after **5 s** and the request is abandoned at **30 s** (C1's SPA→API timeout). The report download alone keeps D2's 60 s, because a render is not a read | The API is the slow part and it already has its own NFRs (PR-7). The client's job is not to add to it, and not to give up before the free instance wakes | Playwright measurement against the deployed API, reported not asserted in CI; the 5 s cold-start sentence is asserted |
| NFR13.4 | A live run's progress is smooth and never blocks the UI | The run's progress is read **every 5 s**, exactly as BR12.13 fixes it, and the screen names the run's stage in words between polls; no interaction is blocked | BR12.13 is the design's own rule; a client that polls faster is a client the rule does not describe | A test that the poll interval is 5000 ms (asserted against BR12.13's constant), and a Playwright check that a click still works during a run |
| NFR13.5 | Long lists stay responsive | The paged feedback list renders one page (≤ 200 rows) in ≤ 200 ms of scripting and keeps the DOM under ~300 nodes; a theme list, which may not be cut (NFR13.25), renders through a bounded scroll window so the DOM stays under ~300 nodes however many themes exist | The two lists have different rules — one is paged by the API, one may not be truncated — so the DOM bound is met by windowing the theme list, not by cutting it | A `vitest` benchmark over each list: 200 feedback rows, and 500 themes through the window |
| NFR13.6 | The bundle does not grow by accident | **Initial JS ≤ 200 KB gzipped** — the shell, the router and the six screens; the landing route carries the 3D scene in its **own** chunk (≤ 450 KB gzipped) and is `lazy()`-loaded, so a signed-in person never downloads it. The build fails a budget assertion | Measured today: the entry is **1,578,509 B raw ≈ 392 KB gzip**, driven by `three`/`drei` imported through `Landing.jsx` → `Canvas3D.jsx`. The functional design's own ceiling is 200 KB, so the scene must move off the entry path rather than shrink | `vite build` with a per-chunk assertion in the pipeline, and the entry chunk named in the assertion |

| NFR13.45 | Every screen meets WCAG 2.1 AA | Contrast ≥ 4.5:1 for body text and ≥ 3:1 for large text and UI edges in **both** themes; every control reachable and operable by keyboard; a visible focus ring; the live run announced through `aria-live="polite"`; no information carried by colour alone | NFR5 |

| NFR13.46 | Every screen works from 320 px to 1440 px | No horizontal scrolling at 320 px; the shell's navigation collapses to a menu below 768 px; tap targets ≥ 44 px; tables scroll inside their own container rather than scrolling the page | NFR8 |

## The three waits a person actually experiences

| Wait | What they see | Bound |
|---|---|---|
| CDN → first paint | the shell, with the skeleton | NFR13.1 |
| shell → data | the screen's loading state, never a spinner over stale numbers | NFR13.2, NFR13.3 |
| a run streaming | the progress bar and the run's counts; **no figure from the previous run** | NFR13.4, and BR12.14 |
| a cold API | the cold-start sentence after 5 s, then data or a timeout at 60 s | NFR13.3 |

## What is deliberately not a performance requirement

- **Charts.** The dashboard's views are tables and bars drawn from already-fetched arrays; a
  charting library would add 100 KB to save no API call. Rendering cost is covered by NFR13.5.
- **Offline.** There is no service worker and no cache: a stale dashboard is worse than a
  reload, and the product has no offline use case.
- **A loading spinner longer than the data takes.** The states are bounded, not decorative.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.45 | NFR-A1 (accessibility) |
| NFR13.46 | NFR-R1 (responsive) |
| NFR13.1 | NFR-P1 |
| NFR13.2 | NFR-P2 |
| NFR13.3 | NFR-P3 |
| NFR13.4 | NFR-P4 |
| NFR13.5 | NFR-P5 |
| NFR13.6 | NFR-P6 |

## Sources

- PR-7's API budget and NFR3's 5 s from `inception/requirements-analysis/requirements.md`.
- The free instance's 15-minute sleep and ~30 s wake from `team.md` > Deployment.
- The current `vite build` chunk warning, read from this repository's build output.
