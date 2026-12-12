---
name: blind-test
description: Use when a `next` card asks you to write held-out hypotheticals, make or judge blind predictions, or diagnose scored misses.
---

## Steps
Diagnosis is a separate post-scoring role. Only its card author may inspect the affected misses and evidence to choose a repair; never revise a judgment.

Your dispatch names a card: run `python -m core card <id>` once and follow what it prints; that is your instruction, and its `Author:` ID goes on every record you add. Do only the role the card names. A case writer writes new held-out hypotheticals and never predicts. A predictor reads only what its card allows: the soul predictor reads only the listed compiled outputs, and the control predictor reads nothing about the person; neither reads notes, ledgers, memories, or sessions. A judge compares the two unlabeled predictions with the person's answer, using only what the card shows (no `blind show`, ledgers, notes, or repository sources), and records whether each was directionally true. Return the one line the card asks for; everything else is in the ledgers.
