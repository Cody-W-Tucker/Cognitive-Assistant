---
name: persona-workflow
description: Orchestrate the gated persona learning workflow from interview through evidence, situations, compilation, and skill improvements.
---

## When To Use
Use to run or resume the repository's persona loop, or to decide which workflow stage comes next.

## Do Not Use
Do not interview on behalf of the person, compress their answers into a profile, or advance past a failed gate. Do not pass raw transcripts to the main context as finished deliverables.

## Run The Loop
1. Run `python -m core doctor` (or `ca doctor`) and identify the first pending or unhealthy stage and profile.
2. For `interview`, conduct `persona-interview` in the main context, one question at a time. It is the only stage run directly by the main agent.
3. For `evidence`, `situations`, `compile`, or `skills`, dispatch a subagent with only the stage skill and scoped inputs it needs. The subagent returns completed artifacts and a compact status, not raw source material. If subagents are unavailable, run the stage skill in a fresh context/session.
4. After every stage, run `python -m core doctor --stage <stage>` (or `ca doctor --stage <stage>`). Repair and rerun that stage until the gate passes. Never advance based only on a worker's report.
5. Optionally spot-check records with `python -m core evidence show <id>` or `python -m core evidence list`; do not ingest transcripts into the main context.
6. Continue in doctor-reported order. Compile produces the profile and alignment artifacts; skills validates the shipped skill store.
7. Report completed gates, outputs, counts/IDs, and any remaining doctor findings.

Each dispatched worker gets a narrow assignment: evidence sources for evidence; evidence IDs and compass directions for situations; the compile run and profile inputs for compile; one named shipped skill plus relevant new evidence/situation IDs for skill enhancement.
