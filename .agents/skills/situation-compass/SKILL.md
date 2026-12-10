---
name: situation-compass
description: Cluster current evidence IDs into a named situation using the fixed four-direction compass.
---

## When To Use
Use as a subagent stage when evidence needs to be organized into a graded situation in the ledger.

## Build A Situation
1. Read the evidence IDs you were given with `python -m core evidence show <id>` (or `python -m core evidence list --json`).
2. Dispatch one researcher per direction with its brief from `references/direction-briefs.md`, the situation statement, and the relevant IDs. Without subagents, work through the directions in order.
   - North: where it came from, the context and underlying aspects.
   - West: what is similar, what recurs, which parts matter most.
   - East: what opposes it, where it breaks, its edge cases.
   - South: what the person actually did afterwards.
   Each researcher records any new source with `persona-evidence` and returns findings plus evidence IDs, or `none found`.
3. Run `python -m core situation template` and fill it: `profile`, `summary` (the situation in one line), `translation` (what the person said -> what they meant), `reason`, `model`, and for each direction `findings` plus its `evidence` ID list. Add `skills` with any shipped skill slugs this situation bears on.
4. Run `python -m core situation add FILE`. The output is `<id> grade=<n> thin=<directions>`.
5. Run `python -m core doctor --stage situations`. While it fails, send researchers back to the thin directions (South first; it decides the grade) and add a revised record with `"supersedes": "<id>"`.
6. Run `python -m core situation handoff` to confirm the situation appears among eligible items.
7. Return the situation ID, grade, evidence IDs, thin directions, and the gate result.
