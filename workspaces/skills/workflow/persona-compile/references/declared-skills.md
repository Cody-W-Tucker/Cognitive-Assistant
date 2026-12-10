# Declared profile skills

Compile each listed skill under `workspaces/skills/<profile>/<slug>/SKILL.md` from its listed profile headings. Generated frontmatter must include `name` equal to slug, the stated `source_group`, `source_profile` equal to the profile, and `compatibility: opencode`.

## Existential

- `mode-detection` (`group-1`): Core Frame; High-Leverage Signals; Interpretation Rules.
- `decision-calibration` (`group-2`): Success Conditions; Constraint Map.
- `relational-orientation` (`group-3`): Growth / Trajectory; Counterpart Implications; Open Questions.

## Operational

- `scope-framing` (`group-1`): Core Frame; High-Leverage Signals; Salience Structure.
- `failure-recovery` (`group-2`): Lived Thresholds; Mode Shifts; Breakdown and Repair.
- `complexity-reduction` (`group-3`): Quality Detection; Artifact Relation; Success Conditions.
- `boundary-handoff` (`group-4`): Tensions and Tradeoffs; Boundary Conditions; Counterpart Implications.

See `profiles/existential/prompts/skills_creation_template.md` and `profiles/operational/prompts/skills_creation_template.md` for synthesis guidance. Create exactly the declared skills, at least one per declared group. Skills are conditional capabilities, not profile summaries.

## Operational tools

Create exactly one spec for each supported tool:

- `memory.md`: Memory agent for durable continuity and retrieval.
- `tasks.md`: Task agent for capturing, shaping, and retrieving commitments.

Use `profiles/operational/prompts/tool_specs_creation_template.md` for output requirements and `profiles/operational/prompts/memory.md` / `profiles/operational/prompts/tasks.md` for generic tool contracts.

## Profile section contracts

Existential profile headings: Core Frame, High-Leverage Signals, Interpretation Rules, Success Conditions, Constraint Map, Growth / Trajectory, Counterpart Implications, Open Questions.

Operational profile headings: Core Frame, High-Leverage Signals, Salience Structure, Lived Thresholds, Breakdown and Repair, Quality Detection, Artifact Relation, Mode Shifts, Success Conditions, Tensions and Tradeoffs, Boundary Conditions, Counterpart Implications.

Include each heading when creating a profile; mark unexplored topics open instead of inventing content. Write positively as translations and practical cues. Include `Situations Worth Watching` with concrete cues, not a fault inventory.
