---
name: persona-compile
description: Compile evidence into a positive profile and alignment artifacts using independent drafts and synthesis.
---

## When To Use
Use as a subagent stage when the doctor reports compile as the current stage, or when the person asks for a replay on a new model.

## Ensemble Compile
1. Run `python -m core compile prepare --profile P`. It prints the run directory containing `draft-prompt.md`.
2. Dispatch at least three drafter subagents, on different model providers when the harness allows. Give each the path to `draft-prompt.md` and a label; each writes `candidate-<label>.md` into the run directory.
3. Run `python -m core compile synthesize --profile P`. It prints the path to `synthesis-prompt.md`.
4. Dispatch a synthesis subagent with that path. It applies the 2-of-3 consensus rule and writes `workspaces/P/artifacts/human_profile.md`, stating each point as a strength and decoding rule: "when they say X, they mean Y", and what helps them act on it.
5. Repeat steps 1-4 for each profile in scope.
6. Write `workspaces/alignment/artifacts/INTERACTION_POSTURE.md` from `profiles/alignment/prompts/interaction_posture_seed.md` and the compiled profiles, then `SOUL.md` from `soul_seed.md`, the profiles, and the posture.
7. Write profile skills from `profiles/P/prompts/skills_creation_template.md` at `workspaces/skills/P/<slug>/SKILL.md`, one atomic capability each. For a skill the person should call themselves (for example emotional candor), set `invocation: human` and `disable-model-invocation: true`.
8. For the operational profile, write tool skills from `profiles/operational/prompts/tool_specs_creation_template.md` at `workspaces/skills/tools/<tool>/SKILL.md` with `name`, `description`, and `tool: <tool>` frontmatter.
9. Run `python -m core alignment-spec skeleton --output FILE`. Dispatch a subagent to fill each item's `check`, `satisfied`, `failed`, `fix`, and `skills` from the skill store. Then run `python -m core alignment-spec build --cues FILE`.
10. Run `python -m core doctor --stamp`. Put the printed stamp as the last line of SOUL.md, INTERACTION_POSTURE.md, and alignment_spec.md, replacing any existing `<!-- ca-compiled: ... -->` line, so each file carries exactly one stamp.
11. Run `python -m core doctor --stage compile` and `python -m core doctor --stage skills`. Fix what they report and rerun until both pass.
12. Return the artifact paths, run directory, candidate labels, and both gate results.
