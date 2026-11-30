# Scalability Design — u5-web-client

**Upstream:** `../nfr-requirements/scalability-requirements.md` (NFR13.24–13.28),
`../functional-design/functional-spec.md`, `inception/requirements-analysis/requirements.md`
(FR4.6), `inception/contract-design/contract-summary.md` (C1).

## Three lists, three rules

| List | Rule | Why it differs |
|---|---|---|
| Feedback records | **paged** — one API page at a time | the API pages; the client must not defeat it |
| Themes (loved, complaints) | **windowed** — all rows in the array, a visible slice in the DOM | FR4.6 forbids a cut, and a cut is what a pager would be |
| Recommendations and trends | **windowed**, same component | they are per-theme arrays of the same size |

Windowing is the mechanism that lets "show everything" and "≤ ~300 DOM nodes" both be true. The
window is 40 rows plus 10 of overscan; the scroll container's height reflects the full array, so
dragging the scrollbar does not lie about how much there is.

## What the client fetches, and what it refuses to

| Screen | Fetches | Refuses |
|---|---|---|
| Dashboard | one `GET /dashboard` | a second call per panel |
| Feedback | one `GET /feedback?page=N&size=50` | all records, to filter in the browser |
| Team | `GET /workspaces` and the member list | the members' emails (the API does not return them) |
| Reports | nothing until a button is pressed | a prefetch of the PDF |

The refusal column is the point: every "fetch everything and filter" is a screen that dies at
10,000 records, and the API already offers the page.

## Bundle growth

| Growth | Bounds |
|---|---|
| A new screen | its own route chunk; the entry must not grow |
| A new dependency | a tech-stack decision, and a chunk budget for it |
| A chart | not allowed (TS-U5-6) |

`manualChunks` names the landing scene, the report panel and the public form, so the entry stays
the shell plus the six screens. The size assertion fails the build per chunk, which is the only
version of this rule that survives a busy week.

## Past the page, named

| Situation | Answer | Deferred |
|---|---|---|
| More than 200 records | page through them | a date-range filter on the feedback screen |
| More than ~500 themes | the window scrolls | a per-category filter |
| A workspace with 50,000 records | the same page size; the API's own ceiling applies | server-side export streaming (already built in U3) |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.24 | NFR-SC1 |
| NFR13.25 | NFR-SC2 |
| NFR13.26 | NFR-SC3 |
| NFR13.27 | NFR-SC4 |
| NFR13.28 | NFR-SC5 |
