---
name: skill-enhance
description: Revise one existing shipped skill using new, attributable evidence while preserving its useful behavior.
---

## When To Use
Use as a bounded subagent when new evidence or a situation suggests an existing shipped skill should change.

## Do Not Use
Do not enhance multiple skills at once, invent user preferences, replace the skill wholesale without justification, or apply a revision without presenting its validated diff.

## Review And Propose
1. Run `python -m core skill review <slug>` and inspect the current skill plus its linked evidence and situations.
2. Draft a complete revised skill file as a separate proposal. Keep useful existing behavior; change only what the new evidence supports. Cite relevant evidence and situation IDs in the proposal rationale.
3. Run `python -m core skill diff <slug> FILE`. The command must validate the proposed skill; resolve validation errors before returning it.
4. Present the validated diff and the supporting IDs for review. Do not write over the shipped skill yourself.
