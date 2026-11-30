# Practices Discovery — Questions

## Q1. [Quality] Build a thin end-to-end slice first?

A walking skeleton is a minimal version that runs the whole way through — sign in, choose a folder, run the analysis, see both views, download a report — built first to prove the pieces connect before the real features go in.

- A. Yes — prove the whole path end to end first, then widen each part
- B. No — build each layer in order and integrate at the end
- C. Not yet decided
- X. Other (please specify)

[Answer]: A. Yes — prove the whole path end to end first, then widen each part

## Q2. [Quality] How should tests be written?

The scan found no test runner, no fixtures and no CI, so this is a fresh choice rather than an observed habit.

- A. Test-after: build the layer, then write and run that layer's tests
- B. TDD: write the failing test first, then make it pass
- C. BDD: write the scenario first, then the code behind it
- D. A mix: scenarios before the work, unit tests after
- E. Not yet decided
- X. Other (please specify)

[Answer]: D. A mix: scenarios before the work, unit tests after

## Q3. [Quality] The 80% coverage floor: whole repository or only new code?

The repository starts at 0% because there are no tests at all.

- A. Only new and changed code (delta) — the existing 0% is accepted as the baseline
- B. Whole repository — the floor applies to everything that ships
- C. No coverage floor for v1
- D. Not yet decided
- X. Other (please specify)

[Answer]: B. Whole repository — the floor applies to everything that ships

## Q4. [Release] How does a change reach production?

The repository deploys both hosts on push to `main`, with no staging tier.

- A. Straight to production on merge to `main`; rollback by reverting the commit
- B. A staging step on merge, then a manual production release
- C. Deploy manually when someone decides it is ready
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. Straight to production on merge to `main`; rollback by reverting the commit

## Q5. [Developer] Do we adopt formatters and linters now?

Adopting them means a formatting-only pass across roughly 5,800 lines before any feature work.

- A. Yes — Black and Ruff for Python, Prettier and ESLint for the frontend, run before merge
- B. Linters only, no reformatting pass
- C. Defer both until after v1
- D. Not yet decided
- X. Other (please specify)

[Answer]: D. Not yet decided — deferred until after v1 so the deadline is not spent on a reformatting pass

## Consolidated Summary Confirmation

- Build a thin end-to-end slice first: sign in, choose a folder, run the analysis, see both views, download a report, then widen each part.
- Tests are a mix: scenarios are written before the work, unit tests after it.
- The 80% coverage floor applies to the whole repository, not only new code.
- Changes go straight to production on merge to `main`, and a rollback is a revert.
- Formatters and linters were left undecided, so the default is to defer them until after v1.

- Looks correct
- Request changes

[Answer]: Looks correct
