---
name: persona-workflow
description: Orchestrate the gated persona learning workflow from interview through evidence, situations, compilation, and skill improvements.
---

## When To Use
Use to run or resume the repository's persona loop, or to decide which workflow stage comes next.

## Run The Loop
1. Run `python -m core doctor` (or `ca doctor`). Read `Current stage:` and the `Next:` line.
2. Run the stage it names:
   - `interview`: conduct `persona-interview` yourself, in the main context, with the person.
   - `evidence`: dispatch a subagent with `persona-evidence`, the profile, and the note paths and line ranges to record.
   - `situations`: dispatch a subagent with `situation-compass`, a one-line situation statement, and the evidence IDs to cluster.
   - `compile`: dispatch a subagent with `persona-compile` and the profile(s) to compile.
   - `skills`: dispatch a subagent with `skill-enhance`, one shipped skill slug, and the new evidence and situation IDs behind the change.
   Each subagent returns IDs, paths, counts and its gate result. If the harness has no subagents, run the stage skill in a fresh session.
3. Gate the stage: `python -m core doctor --stage <stage> [--profile <profile>]`. Exit 0 and `Gate passed` mean the stage is done. Otherwise send the gate output back to the same subagent and rerun the gate.
4. Spot-check a few returned records with `python -m core evidence show <id>` or `python -m core situation show <id>` and confirm each claim matches its quote.
5. Return to step 1 and continue until doctor reports `complete`.
6. Report each passed gate, the artifact paths, the record counts and IDs, and the doctor's final output.
