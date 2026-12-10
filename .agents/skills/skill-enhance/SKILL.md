---
name: skill-enhance
description: Revise one existing shipped skill using new, attributable evidence while preserving its useful behavior.
---

## When To Use
Use as a subagent stage when new evidence or a situation bears on one existing shipped skill.

## Review And Propose
1. Run `python -m core skill review <slug>`. Read the current skill, its validation result, and the linked evidence and situations, noting which are newer than the skill.
2. Write the complete revised `SKILL.md` to a separate file. Keep the behavior that still holds and change the parts the new evidence supports.
3. Run `python -m core skill diff <slug> FILE`. When it reports a validation error, fix the file and rerun until it validates.
4. Return the validated diff with the evidence and situation IDs behind each change, for the person to approve before the shipped skill is replaced.
