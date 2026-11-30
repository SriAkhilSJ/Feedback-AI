# Scalability Requirements — u4-reports

**Upstream:** `functional-design/functional-spec.md` ("How the PDF is built", open question 1),
`functional-design/rules.md` (BR11.9), `inception/requirements-analysis/requirements.md`
(FR6.1, FR4.6), `aidlc/spaces/default/memory/team.md` (Deployment > Runtime limits).

"Scalable" for a report means one thing: **the cost of the document is a function of what it
prints, not of how much feedback the business happens to have collected.** That is what the
aggregate shape buys, and these requirements say where it stops.

| ID | Requirement | Target | Bounds |
|---|---|---|---|
| NFR12.24 | The document's size follows the theme count, never the record count | 50 records and 5,000 records with the same themes produce the same document, to the byte apart from the stamped counts | Themes, recommendations and trends are already aggregates; the fact list is O(themes + recommendations + trends). A record's text never enters a fact (BR11.5) |
| NFR12.25 | There is no top-N cut and no truncation | Every theme, recommendation and trend the read returns is printed, in the read's order (BR11.9) | FR4.6 forbids it. A report that quietly shows "top 20" is a report that misrepresents a business with 40 complaints |
| NFR12.26 | The extreme is named, not absorbed | Above roughly 500 themes the render is allowed to be slow and large; the mitigation is an on-demand row source in the theme table, recorded as an NFR-design item, not a product change | The honest ceiling: a pathological run is a pathological document, and truncating it would be the lie NFR12.25 forbids |
| NFR12.27 | Concurrent downloads are counted, not queued | No lock, no queue, no job; two simultaneous downloads are two renders on one worker | The alternative — a per-workspace render lock — turns a read into a contended resource with a stale-lock failure mode this Unit would then have to design a recovery for |
| NFR12.28 | The metadata reads stay constant-size as the workspace grows | Three bounded reads regardless of record count: one count, two one-row date reads | The failure this prevents is a report whose "records in this workspace" figure shrinks as the workspace grows, because PostgREST capped the select |
| NFR12.29 | Growth past the ceiling is written down | A date-range report and a stored job with a download link are the two shapes that would raise it; both are deferred by name, with the reason | A ceiling is acceptable only when the way past it is documented and not accidental |

## What grows with what

| Object | Grows with | Removed by |
|---|---|---|
| The PDF's page count | Theme count (a few pages per hundred themes) | A narrower run; nothing truncates it |
| The CSV's row count | Facts, i.e. themes + recommendations + trends | The same |
| Memory | The fact list plus one sheet of flowables | The render finishing |
| Anything stored | **Nothing.** No file, no table, no cache, no job | — |

The last row is the point: this Unit adds no growth curve, no retention question and no
cleanup job. What it leaves behind is a log line and a document on the person's disk.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR12.24 | NFR-SC1 |
| NFR12.25 | NFR-SC2 |
| NFR12.26 | NFR-SC3 |
| NFR12.27 | NFR-SC4 |
| NFR12.28 | NFR-SC5 |
| NFR12.29 | NFR-SC6 |

## Sources

- FR4.6's no-top-N rule and FR6.1's six sections from requirements.md.
- The themes-are-aggregates claim from `backend/app/services/dashboard.py`.
- The row-cap failure mode from `backend/app/services/records_export.py`'s own docstring.
- The single-worker, 512 MB topology from `aidlc/spaces/default/memory/team.md`.
