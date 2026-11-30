# Delivery Planning — Questions

A **Bolt** is one build pass over a piece of the work, ending in something that runs. These questions decide the order the Bolts are built in.

## Q1. [Delivery] What should the first Bolt prove?

You already affirmed a thin end-to-end slice. This confirms it is the first Bolt rather than a later one.

- A. The thin end-to-end slice — sign in, workspace, folder run, both views, on real data
- B. The riskiest part first — the model call and masking
- C. The most valuable part first — the dashboard views
- D. A mix, starting with the slice and taking the risks inside it
- E. Not yet decided
- X. Other (please specify)

[Answer]: A. The thin end-to-end slice — sign in, workspace, folder run, both views, on real data

## Q2. [Delivery] How big should one Bolt be?

- A. One Unit of Work per Bolt
- B. Bundle related Units when they share a Definition of Done
- C. Thin slices that cut across Units
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. One Unit of Work per Bolt

## Q3. [Delivery] Can several Bolts be built at the same time?

- A. One at a time, serially
- B. Several in parallel once the slice lands, since U2, U3 and U4 do not depend on each other
- C. Not yet decided
- X. Other (please specify)

[Answer]: A. One at a time, serially

## Q4. [Delivery] Is anything outside this team going to hold us up?

- A. Nothing known — the model API key, hosting and test data are ready
- B. The model API key or credit is not confirmed
- C. The hosting accounts are not confirmed
- D. There is no real feedback data to test with
- E. More than one of these
- X. Other (please specify)

[Answer]: A. Nothing known — the model API key, hosting and test data are ready

## Q5. [Delivery] What worries you most about this build?

- A. That the existing app does not run end to end
- B. That the model call or masking misbehaves
- C. That tenant isolation is not really enforced
- D. That the 80% coverage floor cannot be reached today
- E. Not yet known
- X. Other (please specify)

[Answer]: E. Not yet known

## Consolidated Summary Confirmation

- The first Bolt is the thin end-to-end slice: sign in, workspace, folder run, both views, on real data.
- One Unit of Work per Bolt, and Bolts run one at a time.
- No external blocker is known: the model API key, hosting and test data are treated as ready.
- The biggest worry is not yet named, so the sequencing rationale will carry the three checks the feasibility stage flagged instead.

- Looks correct
- Request changes

[Answer]: Looks correct
