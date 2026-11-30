# Performance Requirements — u1-walking-slice

**Stage:** NFR Requirements · **Unit:** U1 · **Date:** 2026-11-29
**Sources:** `inception/requirements-analysis/requirements.md` (NFR3), `functional-design/functional-spec.md`, `codekb/.../technology-stack.md`

| ID | Requirement | Target | Measured by | Source |
|---|---|---|---|---|
| NFR3.1 (PR-1) | Dashboard render on a warm instance | ≤ 5 s at p95 over 20 consecutive loads, 1,500 records already analysed | browser timing on the dashboard route | NFR3 |
| NFR3.2 (PR-2) | Cold start | excluded from PR-1; the UI states "a cold start can take about 30 seconds" after 5 s of waiting | manual observation on the free host | NFR3 |
| PR-3 | Run status poll | ≤ 300 ms per poll response | API timing | FR2.5 |
| PR-4 | Masking overhead per record | ≤ 5 ms for a 1,000-character text | unit benchmark | FR4.1 |
| PR-5 | Provider call per record | 30 s connect, 60 s read; a batch of 1,500 records processed within the run | run timings | FR4.2 |
| PR-6 | Theme ranking over 1,500 records | ≤ 200 ms | unit benchmark | FR4.5 |
| PR-7 | Report generation | ≤ 10 s for the PDF at 1,500 records, on demand | request timing | FR6.1 |

## Notes

- No caching layer is introduced. At this data size the database and a single query per panel are sufficient, and a cache would add invalidation risk for no measured gain.
- The 5-second target is explicitly a warm-instance measurement. Reporting it without that condition would let a cold start pass or fail the same test at random.
