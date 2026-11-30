# Feasibility & Constraints — Questions

## Q1. [Architect] Which AI provider does the feedback analysis call?

The analysis needs a model, and the provider decides cost, privacy handling and how much wiring is left before today's deadline.

- A. OpenAI
- B. Anthropic (Claude)
- C. Google Gemini
- D. Any is fine — pick the fastest to wire up
- E. Not decided yet
- X. Other (please specify)

[Answer]: X. Other — an OpenAI-compatible provider; Google Gemini and OpenAI are both acceptable, so the code targets the OpenAI-compatible interface

## Q2. [DevSecOps] What must be stripped before feedback text leaves the system?

You chose an external model with personal data masked. This fixes what "masked" means, so it is a rule rather than an intention.

- A. Direct identifiers only: names, email addresses, phone numbers, account IDs
- B. Anything that could identify a person, including free-text references to individuals
- C. Nothing — raw feedback text is fine
- D. Not sure — mask the obvious personal data and document the rule
- E. Not applicable
- X. Other (please specify)

[Answer]: D. Not sure — mask the obvious personal data and document the rule

## Q3. [Compliance] Which privacy rules and retention apply?

This decides whether the MVP needs deletion and export paths, and how long feedback may be kept.

- A. GDPR (EU users) — support deletion and export on request
- B. CCPA (California users) — support deletion and disclosure on request
- C. No specific regulation applies; follow good practice
- D. Not sure — assume GDPR-grade handling
- E. Not applicable
- X. Other (please specify)

[Answer]: D. Not sure — assume GDPR-grade handling

## Q4. [Delivery] What could block finishing today?

Anything already blocking is a constraint the plan should name now rather than discover during the build.

- A. Nothing known — the model API key and hosting are ready
- B. The AI provider's API key or credits are not ready
- C. The hosting account is not ready
- D. There is no real feedback data to test with
- E. Not yet known
- X. Other (please specify)

[Answer]: E. Not yet known

## Consolidated Summary Confirmation

- The AI analysis calls an OpenAI-compatible API; Google Gemini and OpenAI are both acceptable, so the code targets the OpenAI-compatible interface rather than one vendor.
- Personal data is masked before feedback text leaves the system, under a documented rule covering the obvious identifiers; the exact scope is not yet settled.
- GDPR-grade handling is assumed until told otherwise, so deletion and export paths are in scope.
- No delivery blocker is known yet, but the model API key, the hosting account and available test data are unverified, so the plan treats them as checks rather than assumptions.

- Looks correct
- Request changes

[Answer]: Looks correct
