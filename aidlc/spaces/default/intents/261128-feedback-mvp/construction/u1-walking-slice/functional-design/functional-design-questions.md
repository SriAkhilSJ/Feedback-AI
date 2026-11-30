# Functional Design — Questions (u1-walking-slice)

## Q1. [Architect] What sentiment bands turn a score into positive, neutral or negative?

The model returns a score, and the dashboard counts positives and negatives from it.

- A. Positive above +0.05, negative below −0.05, neutral between
- B. Positive above +0.2, negative below −0.2, neutral between
- C. Positive above 0, negative below 0, no neutral band
- D. Not yet decided
- X. Other (please specify)

[Answer]: D. Not yet decided — chosen for this Unit: positive above +0.05, negative below −0.05, neutral between

## Q2. [Architect] What mention count makes a theme appear in the top views?

Every theme above the threshold is shown, with no fixed count.

- A. 2 or more mentions
- B. 3 or more mentions
- C. 5 or more mentions
- D. Not yet decided
- X. Other (please specify)

[Answer]: D. Not yet decided — chosen for this Unit: 2 or more mentions

## Q3. [Architect] How are CSAT and NPS derived from sentiment?

Both are proxies, and both are labelled as such.

- A. CSAT = share of positive records; NPS = (positive − negative) as a percentage
- B. CSAT = share of positive records; NPS = share of positive minus share of negative, scaled to −100..100
- C. Both are the mean sentiment score expressed as a percentage
- D. Not yet decided
- X. Other (please specify)

[Answer]: D. Not yet decided — chosen for this Unit: CSAT as the share of positive records; NPS as positive share minus negative share on a −100..100 scale

## Consolidated Summary Confirmation

- Sentiment bands are ±0.05: above positive, below negative, between neutral.
- A theme appears in the top views from 2 mentions upward, with no fixed count.
- CSAT is the share of positive records; NPS is the positive share minus the negative share on a −100 to +100 scale; both are labelled sentiment-derived.

- Looks correct
- Request changes

[Answer]: Looks correct
