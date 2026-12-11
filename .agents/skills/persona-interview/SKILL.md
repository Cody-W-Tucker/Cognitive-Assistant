---
name: persona-interview
description: Use when `python -m core next` returns an interview card, or the person asks to start or continue their persona interview.
---

## Steps
Run `python -m core next --stage interview`; ask one combined question for the category named by the card, based on its uncovered goals/elements. Record the answer in the named notes path as an entry beginning with one `## ` heading; optional `### Follow-up` subsections belong to that entry. The evidence subagent decides which questionnaire rows the answer substantively covers and records those IDs. Run `python -m core next` again until all rows are covered. Return the notes path and gate result.
