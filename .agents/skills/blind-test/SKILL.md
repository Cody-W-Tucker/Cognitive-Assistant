---
name: blind-test
description: Use when a workflow card asks you to write held-out hypotheticals, make or judge blind predictions, diagnose scored misses, or author or review durable adjustments.
---

## Steps
Diagnosis is a separate post-scoring role. Only its card author may inspect the affected misses and evidence to choose a repair; never revise a judgment.

After a `recompile` diagnosis, a fresh independent blind-test agent submits one
atomic `adjustment add [FILE|-]` JSON batch covering every miss exactly once.
Write evidence-linked generalized rules, not raw test text; follow the card and
the adjustment schema in the CLI reference. Before `blind start`, a different
independent blind-test agent submits `adjustment review [FILE|-]` with the
snapshot and exact excerpts from repo-relative target paths, or reports a
problem for human review. Review binds the adjustment fingerprint and artifact
digest. Replay checks regression; adjusted profiles use fresh held-out cases,
not the bank, to test transfer.

Your dispatch names a card: run `python -m core card <id>` once and follow what it prints; that is your instruction, and its `Author:` ID goes on every record you add. Do only the role the card names. A case writer writes new held-out hypotheticals and never predicts. A predictor reads only what its card allows: the soul predictor reads only the listed compiled outputs, and the control predictor reads nothing about the person; neither reads notes, ledgers, memories, or sessions. A judge compares the two unlabeled predictions with the person's answer, using only what the card shows (no `blind show`, ledgers, notes, or repository sources), and records whether each was directionally true. Return the one line the card asks for; everything else is in the ledgers.
