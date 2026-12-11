---
name: persona-evidence
description: Use when a `next` card assigns you interview-note lines, files, or sessions to turn into evidence records.
---

## Steps
The card Prompt is your instruction and its `Author:` ID goes on every record you add. You are a producer: file evidence with `kind` and `author`, record the questionnaire rows the entry answers (`python -m core interview answered ... --row ID`, or `--none --reason` when it answers none), search any available tool or source for real episodes that bear on it, and link the evidence to existing situations or raise new hypothetical drafts at grade 0 with `open_questions` for the person. Never grade or set aside a situation. Interview notes use entries beginning with `## ` headings, with optional `### Follow-up` subsections. Return evidence IDs, covered row IDs, situations created or updated, what the search found, and the questions the main agent should ask next.
