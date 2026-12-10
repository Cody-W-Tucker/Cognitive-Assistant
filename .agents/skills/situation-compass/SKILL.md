---
name: situation-compass
description: Cluster current evidence IDs into a named situation using the fixed four-direction compass.
---

## When To Use
Use as a bounded subagent when evidence needs to be organized into a graded situation for the ledger.

## Do Not Use
Do not create evidence by inference, cite unregistered evidence, treat intention as follow-through, or compile persona artifacts.

## Build A Situation
1. Receive a situation prompt and a scoped set of evidence IDs. Read and verify only those records, using `python -m core evidence list` or `python -m core evidence show <id>`.
2. Explore North (origin/context), West (recurrence/importance), East (opposition/failure/edge), and South (actual follow-through). Delegate one sub-subagent per direction when available; otherwise research directions sequentially.
3. Give each direction researcher its brief from `references/direction-briefs.md` and only the relevant evidence/source access. New evidence must follow `persona-evidence` rules: atomic claim, verbatim quote, precise locator, add via CLI, then return IDs. Say none found instead of inventing.
4. Assemble a named situation using `python -m core situation template`, then `python -m core situation add FILE`. Directions contain concise findings and evidence ID lists; optional `skills` lists related shipped skill slugs.
5. Check the result with `python -m core situation show <id>` and `python -m core doctor --stage situations`. Iterate with valid evidence until the gate passes; do not fabricate evidence to reach a grade.
6. Hand off eligible situations with `python -m core situation handoff`. Return situation ID, grade, evidence IDs, thin directions, and gate status.
