---
name: persona-interview
description: Use when `python -m core next` returns an interview card, or the person asks to start or continue their persona interview.
---

## Steps
Run `python -m core next`. Follow the current card, including a readiness check or pause instead of another question. For a shared question, choose one to four listed roots that one concrete scenario tests. Prioritize the single blocking question on a readiness retry. A targeted validation gap has its own instructions.

Dispatch each `next --predict <root> ... --question "<the question>"` card in parallel and pose the question without seeing the predictions. Record the answer verbatim on stdin to `interview add --root <root> ... --title ... --question ... --answer - --reading ...`. Omit roots and prediction for an uncovered gap. Never edit the notes by hand. Hold the answer until the predictors record; use `--without-prediction` only if a worker returned without recording. `interview follow-up` extends an entry before filing or comparison.

Run `python -m core next --wave`. Dispatch pending work together, wait for it, then return to `next`. Only a question card calls for another question.
