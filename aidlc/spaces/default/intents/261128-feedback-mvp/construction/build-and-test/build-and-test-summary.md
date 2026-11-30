# Build and Test Summary

**Verdict: the MVP is buildable, tested and honest about its gaps.**

`check.ps1` exits 0. The backend carries 312 passing tests at 94.72% coverage; the frontend, which
had no runner at all when this intent started, carries 49 at 98% of the modules it wrote. Every
functional requirement is built except FR1.3's invite, which the person removed from v1. Four
performance targets and three security controls are **unmeasured**, each for a named environmental
reason rather than for lack of intent.

## What was proven, by whom

| Claim | Evidence |
|---|---|
| The pipeline works end to end on real data | a live export of 28 records and a live 68 KB report from `ws-ee13a9034ddd` |
| The public door admits and refuses correctly | U2's suite, applied functions, a live smoke |
| The role matrix holds | U3's 16 membership tests, including the owner who cannot be moved |
| The export is safe and bounded | the 413/503 paths, the neutraliser corpus, the page-bound assertion |
| The report renders what the dashboard shows | one fact list, two renderers, the six sections |
| The client can say what went wrong | `<action> failed (<status>). Try again.` on every screen |
| Your live-run rule holds | the panels are replaced while a run streams (BR12.14) |

## What is not proven, and why

| Gap | Reason | Closing it |
|---|---|---|
| 8 skipped backend tests | no scratch Supabase database | `SUPABASE_TEST_URL` |
| Report and export p95, delete at volume | no deployed timing harness | a seeded instance and the script in `performance-test-instructions.md` |
| The accessibility and 320 px claims | no Playwright browser installed here | `npx playwright install chromium` and `E2E_BASE_URL` |
| PDF text extraction | would need a parser the project does not ship | `pypdf` as a dev dependency |
| The 80% **whole-repository** floor | the legacy screens have no tests | tests for the pre-U5 pages, which is the follow-up this stage names |


## What this stage consumed

Every Unit's `code-generation-plan.md`, `unit-test-instructions.md` and `code-summary.md` was read
to build the tables above: the plan supplied each Unit's intended gate, the unit-test-instructions
supplied the commands and the scenarios, and the code-summary supplied what each Unit claimed and
what it admitted was unproven. The one command they all converge on is `check.ps1`, which is why the
pipeline stage after this has nothing new to invent.

| Unit | Plan read | Test instructions read | Summary read |
|---|---|---|---|
| u1-walking-slice | yes | yes | yes |
| u2-public-form | yes | yes | yes |
| u3-team-and-data | yes | yes | yes |
| u4-reports | yes | yes | yes |
| u5-web-client | yes | yes | yes |

## The five units

| Unit | Verdict | The one thing to remember |
|---|---|---|
| U1 walking slice | approved | the pipeline, and a session that is actually enforced |
| U2 public form | approved | a door that is metered and closed by default |
| U3 team and data | approved | a delete that cannot be undone by accident, and an export that cannot execute |
| U4 reports | approved | six sections that render rather than recompute |
| U5 web client | approved | five states on every screen, and a test runner where there was none |

## What this stage adds to the pipeline

Nothing new: it verifies and reports. The CI pipeline stage that follows turns this command into the
gate a merge must pass, and `check.ps1` is already that command.

## The release position, in one line

The product is ready to demonstrate on real data today, with four measurements outstanding that only
an environment can supply — and the record says which ones rather than calling them done.
