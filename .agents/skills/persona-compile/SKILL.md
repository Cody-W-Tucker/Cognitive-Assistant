---
name: persona-compile
description: Use when a `next` card is in the compile stage, or the person asks to rebuild their persona artifacts, for example on a new model.
---

## Steps
Run `python -m core next --stage compile`; the card Prompt is your instruction. Complete the card, run its gate command, and repeat `next` until compile passes. Return artifact paths and gate result.
