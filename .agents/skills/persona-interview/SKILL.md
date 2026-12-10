---
name: persona-interview
description: Use when `python -m core next` returns an interview card, or the person asks to start or continue their persona interview.
---

## Steps
Run `python -m core next --stage interview`; follow the card and record the answer in the named notes path. Format notes as entries, each beginning with one `## ` heading; optional `### Follow-up` subsections belong to that entry. An entry is covered when any evidence source range for the notes file overlaps its line span. Run `python -m core next` again until the gate passes. Return the notes path and gate result.
