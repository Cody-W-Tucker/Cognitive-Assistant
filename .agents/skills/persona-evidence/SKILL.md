---
name: persona-evidence
description: Use when a `next` card assigns you interview-note lines, files, or sessions to turn into evidence records.
---

## Steps
Run `python -m core next --stage evidence`; the card Prompt is your instruction. Interview notes use entries beginning with `## ` headings, with optional `### Follow-up` subsections inside an entry. Cite evidence from the entry and use `python -m core interview rows --profile P` to identify all rows substantively answered, including cross-category rows. Record them with `python -m core interview answered --profile P --source NOTES:A-B --row ID` (repeat `--row`); when the entry answers no row, record `--none --reason "<why>"` instead (no evidence then required). Add evidence with the listed commands, then run `python -m core doctor --stage evidence`. Return evidence IDs, covered row IDs, paths, and gate result.
