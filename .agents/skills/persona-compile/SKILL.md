---
name: persona-compile
description: Compile evidence into a positive profile and alignment artifacts using independent drafts and synthesis.
---

## When To Use
Use as a bounded subagent when the doctor indicates compile is pending, stale, or requested for replay.

## Do Not Use
Do not interview the person, collect evidence, invent profile claims, skip independent drafts, or replace alignment-spec generation with a freeform document.

## Ensemble Compile
1. Run `python -m core compile prepare --profile P`; read the generated `draft-prompt.md` and use its bounded context.
2. Dispatch at least three independent drafter subagents. When the harness allows, use different model providers. Each reads `draft-prompt.md` and writes a distinct `candidate-<label>.md` in that run directory. Do not draft the candidates yourself.
3. Run `python -m core compile synthesize --profile P`. Dispatch a synthesis subagent with the generated `synthesis-prompt.md` and candidates. It applies the prompt's 2-of-3 consensus rule, writes `workspaces/P/artifacts/human_profile.md`, and translates evidence into positive strengths and decoding rules, not a fault inventory.
4. Read `profiles/alignment/prompts/interaction_posture_seed.md` and create INTERACTION_POSTURE.md before SOUL.md, using the compiled profile(s) and evidence. Then read `soul_seed.md` and create SOUL.md with posture and profiles.
5. Create profile skills using `profiles/P/prompts/skills_creation_template.md`. Skills are atomic judgment calls. For a skill best invoked by the person (for example, emotional candor), set `invocation: human` and `disable-model-invocation: true` so it is not auto-loaded and does not impose an unsuitable approach.
6. For operational profile tool skills, use `profiles/operational/prompts/tool_specs_creation_template.md`; write each at `workspaces/skills/tools/<tool>/SKILL.md` with `name: <tool>`, `description: ...`, and `tool: <tool>` frontmatter.
7. Generate alignment checklist cues only with `python -m core alignment-spec skeleton [--output FILE]`. Dispatch a bounded subagent to fill the cues from the whole skill store. Build only with `python -m core alignment-spec build --cues FILE`.
8. Run `python -m core doctor --stamp` and replace any existing `<!-- ca-compiled: ... -->` stamp in SOUL.md, INTERACTION_POSTURE.md, and alignment_spec.md with the printed stamp so each file carries exactly one stamp as its last line, then gate with `python -m core doctor --stage compile` and `python -m core doctor --stage skills`. Repair any reported issues and rerun gates.

Return artifact paths, candidate labels, and both gate results. Keep raw source material and draft deliberations in the run directory, not the main agent handoff.
