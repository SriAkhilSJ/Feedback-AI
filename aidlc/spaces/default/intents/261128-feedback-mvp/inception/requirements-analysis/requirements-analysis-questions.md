# Requirements Analysis — Questions

## Q1. [Product] What must a CSV in the folder contain?

The current reader auto-detects columns, but the MVP needs a stated contract so a business knows what to export.

- A. A feedback text column is required; date, rating and customer name are optional
- B. Feedback text and a date column are both required
- C. Any columns at all — the app detects what it can and never rejects a file
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. A feedback text column is required; date, rating and customer name are optional

## Q2. [Product] What does the public feedback form collect?

This fixes what a visitor can submit and what the analysis receives.

- A. The feedback message only
- B. The message, plus an optional name and email that are never sent to the model
- C. The message plus a required rating
- D. Not yet decided
- X. Other (please specify)

[Answer]: B. The message, plus an optional name and email that are never sent to the model

## Q3. [Security] Exactly which fields are masked before the model sees the text?

You chose "mask the obvious personal data and document the rule". This is that rule.

- A. Email addresses, phone numbers, @handles, and any run of 7 or more digits
- B. Email addresses and phone numbers only
- C. Everything in the record except the feedback text itself
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. Email addresses, phone numbers, @handles, and any run of 7 or more digits

## Q4. [Product] What does "Download report" produce?

The existing module can produce a PDF executive report and a CSV export.

- A. Both a PDF report and a CSV export
- B. A PDF report only
- C. A CSV export only
- D. Not yet decided
- X. Other (please specify)

[Answer]: A. Both a PDF report and a CSV export

## Consolidated Summary Confirmation

- A CSV in the folder needs a feedback text column; date, rating and customer name are optional and detected when present.
- The public feedback form collects the message plus an optional name and email, which are never sent to the model.
- Masking covers email addresses, phone numbers, @handles and any run of 7 or more digits, applied before the model call.
- A report download produces both a PDF report and a CSV export.

- Looks correct
- Request changes

[Answer]: Looks correct
