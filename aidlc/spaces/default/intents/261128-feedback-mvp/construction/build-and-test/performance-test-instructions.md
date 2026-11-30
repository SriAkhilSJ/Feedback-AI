# Performance Test Instructions

Every performance target the intent stated, and the honest state of its measurement.

| Target | Unit | Number | Measured? | How, or why not |
|---|---|---|---|---|
| Export paging | U3 | 200 rows per read | **shape only** | a recording double asserts `limit`; the 10,000-record timing needs a test DB |
| Export memory | U3 | one page, < 32 MB | **yes** | `tracemalloc` over 5,000 records in the suite |
| Report composition | U4 | ≤ 50 ms (200 ms ceiling) | **yes** | a wall-clock assertion over a 500-theme fixture |
| Report memory | U4 | < 64 MB at 500 themes | **yes, by hand** | measured at ~6.8 MB; the CI assertion is a follow-up |
| Report p95 | U4 | ≤ 10 s at 1,500 records | **no** | no deployed timing harness; the target exists so the ceiling has a cost |
| Delete at volume | U3 | ≤ 5 s at 20,000 records | **no** | same; the nine indexes are applied and confirmed in `pg_indexes` |
| Dashboard/screen load | U5 | ≤ 3 s warm | **no** | Playwright timings need a deployment |
| Entry bundle | U5 | ≤ 200 KiB gzip | **yes** | `check:bundle`: 169.1 KiB, gating |
| Client timeout | U5 | 30 s read / 60 s report | **yes** | `api.test.js` asserts both constants |
| Poll interval | U5 | 5 s | **yes** | asserted against BR12.13's constant |

## How to take the measurements that are missing

```
# a scratch database, then the skipped suite
export SUPABASE_TEST_URL=... SUPABASE_TEST_SERVICE_KEY=...
python -m pytest backend/tests/test_public_sql.py -q

# a deployed instance, then the timings the design names
python - <<'PY'
import time, requests
start = time.perf_counter()
r = requests.get(f"{API}/api/records/export", headers=AUTH, stream=True)
for _ in r.iter_content(65536): pass
print("export", time.perf_counter() - start, "s", r.headers.get("content-length"))
PY
```

## The rule this stage applies

A target with no measurement is marked **not measured**, never "met". The three that are unmeasured
are unmeasured for one reason — no scratch database and no deployed harness — and the entry in
`traceability.json` says so rather than implying a pass.

## What is deliberately absent

- **No load generator.** A load test against a free single-worker instance measures the instance.
- **No Lighthouse in CI.** It needs a browser binary this environment does not install; the spec is
  written and the package is declared.
- **No synthetic benchmark suite.** Three measurements with known fixtures are worth more than a
  framework nobody runs.
