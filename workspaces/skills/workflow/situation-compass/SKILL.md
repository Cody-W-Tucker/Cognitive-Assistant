---
name: situation-compass
description: Gather traceable evidence about a person's situation through the fixed four-direction compass.
category: workflow
source_group: cognitive-assistant
compatibility: opencode
---

## When To Use

Use when the person corrects an agent, reaches a personal edge, or asks to develop a persona through an interview. A correction is evidence only as part of a situation.
When you do not know where the artifacts stand, run `ca doctor` or `python -m core doctor` first. Use `persona-compile` to apply eligible, graded situations to persona artifacts; this skill still owns evidence gathering and the downstream handoff.

## Do Not Use

Do not infer a complete situation from the correction alone, invent missing evidence, or make persona changes from an ungraded situation. Do not run model analysis inside this repository's CLI.

## What To Do

1. State the situation in one line and translate what the person said into what they meant. Keep the translation as a hypothesis until evidence supports it.
2. Search the person's available past sessions and notes with whatever search your harness provides. Dispatch a subagent per compass direction if supported; otherwise research each direction sequentially. Use the briefs in `references/direction-briefs.md`.
3. Require each direction to return concise findings and verbatim evidence with a locator (file path, session id, or URL). It must say "none found" rather than infer or invent a quote.
4. Assemble a record from `python -m core situation template`. Fill profile, summary, translation, compass findings and evidence, reason, and model/harness identifier. Keep quotations exact.
5. Add it with `ca situation add FILE` when installed, or `python -m core situation add FILE` from a checkout. The CLI assigns its ID/time and computes its grade. Report the grade and thin directions. Corrections are append-only: use a new record with `supersedes` when revising.
6. When asked to run the learning loop, produce `ca situation handoff` or `python -m core situation handoff` for the downstream harness/agent. The consumer searches for positive and negative examples and proposes positive decoding-rubric edits with ledger IDs.

## Evidence Standard

North is context and underlying aspects; West is recurrence, similarity, and what matters most; East is opposition, breakage, and edge cases; South is what the person actually did afterward. South is decisive for grade. A thin direction is not a license to fill gaps by speculation.
