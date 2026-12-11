---
name: persona-interview
description: Use when `python -m core next` returns an interview card, or the person asks to start or continue their persona interview.
---

## Steps
Run `python -m core next --stage interview --profile P`. The card shows progress, the next uncovered category, every situation raised so far with its open questions, and any viability gaps. Ask the person one question that covers as much of that as possible, preferring the open question whose answer settles the most; pose a concrete hypothetical only when no real episode exists, and mark that entry heading `(hypothetical)`. Append the answer to the notes path as an entry beginning with one `## ` heading; optional `### Follow-up` subsections belong to that entry. Run `python -m core next`, dispatch the evidence card in the background, and ask the next question while it runs. Use each returning subagent's situations and suggested questions to sharpen the next one. Return the notes path and gate result.
