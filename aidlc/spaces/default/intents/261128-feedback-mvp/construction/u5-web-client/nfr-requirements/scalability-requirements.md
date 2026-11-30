# Scalability Requirements — u5-web-client

**Upstream:** `../functional-design/functional-spec.md` (S3, S4, the paging rules),
`inception/requirements-analysis/requirements.md` (FR4.6, FR5.x),
`inception/contract-design/contract-summary.md` (C1),
`aidlc/spaces/default/memory/team.md` (Deployment).

The client's scaling question is not "how many users" — a CDN serves as many as arrive — it is
**what happens on the screen when a workspace has more data than fits comfortably.**

| ID | Requirement | Target | Bounds |
|---|---|---|---|
| NFR13.24 | A long list is paged, never rendered whole | The feedback screen renders one API page (50 by default, up to 200) and offers paging; it never fetches every record to filter in the browser | Rendering 10,000 rows freezes a mid-range phone. The API pages; the client must not defeat it |
| NFR13.25 | A theme list is rendered in full, because the product says so | Every theme the API returns is shown (FR4.6 forbids a top-N cut); the screen stays scrollable and the DOM stays under ~300 nodes per list | A report that truncates is a lie; a screen that truncates is the same lie. The mitigation is scrolling, not cutting |
| NFR13.26 | The bundle does not grow with the feature count by accident | Route-level code splitting: the dashboard, the report download and the public form are separate chunks; the entry bundle stays under NFR13.6's budget | One bundle that carries every screen is the default Vite build and the reason the current build warns about a 500 KB chunk |
| NFR13.27 | Charts and tables are drawn from fetched arrays, not from a library | No charting dependency; bars and tables are CSS and DOM | 100 KB of chart library to draw six bars is the trade this Unit refuses |
| NFR13.28 | Growth past the page is named, not absorbed | Above 200 records per page the answer is paging, not a bigger fetch; a date-range filter is deferred by name | A ceiling is acceptable only when the way past it is written down |

## What grows with what

| Object | Grows with | Bounded by |
|---|---|---|
| DOM nodes on the feedback screen | page size (≤ 200 rows) | NFR13.24 |
| DOM nodes on the dashboard | theme count | NFR13.25 (scrolls; does not cut) |
| Bundle size | routes, not data | NFR13.26 |
| Memory | one page of records plus one dashboard payload | the API's own bounds |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.24 | NFR-SC1 |
| NFR13.25 | NFR-SC2 |
| NFR13.26 | NFR-SC3 |
| NFR13.27 | NFR-SC4 |
| NFR13.28 | NFR-SC5 |

## Sources

- FR4.6's no-top-N rule and C1's paging parameters.
- The current build's chunk-size warning, which NFR13.26 turns into a gate.
