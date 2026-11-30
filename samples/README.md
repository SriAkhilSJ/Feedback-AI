# Sample feedback, ready to upload

Three monthly exports with the four columns the importer reads:

| column | what it is | accepted aliases |
|---|---|---|
| `date` | when the feedback arrived | `submitted at`, `created at`, `timestamp`, … |
| `customer` | who wrote it | `name`, `reviewer`, `user`, … |
| `rating` | 1–5, optional | `score`, `stars`, `satisfaction` |
| `feedback` | the text itself | `text`, `comment`, `review`, `message`, … |

Only `feedback` is required. A file with no text column is reported as unreadable
and the rest of the folder is still processed.

## On a phone

A phone browser cannot open a folder picker, so the app accepts several files at
once instead:

1. Download the three CSVs (or the zip and extract it).
2. Open **Upload Datasets** → **Browse for a folder**.
3. Select all three files in the picker. iOS Files and Android Files both allow
   multi-select; the "folder" wording is a desktop convenience.
4. Press **Run Analysis**. The stage and elapsed time appear above the numbers,
   and the previous run's figures stay hidden until this one finishes.

## What the data is built to show

- September and October are mostly complaints about **checkout crashes**, **slow
  support**, **high pricing** and a **mobile layout** that is unreadable.
- November repeats those, so the trends panel has something real to compare
  rather than a flat line.
- A few genuinely positive rows (fast delivery, helpful support) keep the
  sentiment split from being one-sided.

All names are invented. The text is written by hand, not generated, so the
themes are recognisable in the output.
