---
name: persona-evidence
description: Use when a `next` card assigns you interview-note lines, files, or sessions to turn into evidence records.
---

## Steps
Run `python -m core next --stage evidence`; the card Prompt is your instruction. Interview notes use entries beginning with `## ` headings, with optional `### Follow-up` subsections inside an entry. Cite evidence from the entry; any source range overlapping an entry's line span covers the whole entry. Add evidence with the listed commands, then run `python -m core doctor --stage evidence`. Return evidence IDs, paths, and gate result.
