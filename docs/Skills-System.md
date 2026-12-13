# Skills System

There are two skill stores with different jobs:

- `.agents/skills/<slug>/SKILL.md` contains the skills that run this repository's
  persona loop. The harness loads these skills; `persona-workflow` runs the
  cards from `python -m core next` and dispatches bounded work to stage skills.
- `workspaces/skills/<group>/<slug>/SKILL.md` contains skills delivered for
  downstream agent use. The flake's `lib.artifacts.skills` lists this store.

Each shipped skill in `workspaces/skills/` requires `name` and a `description`
that starts with "Use " and states when to load the skill (enforced by
`core/skill_engine.py`). The description is what a harness reads to decide
whether to load a skill, so it carries the trigger; the body says what to do.
Loop skills in `.agents/skills/` follow the same rule.

Optional `invocation: agent|human` defaults to `agent`;
human-invoked skills must also set `disable-model-invocation: true`. Optional
`tool: <name>` identifies operational tool skills in the shipped store.

## Loop skills

- `persona-workflow`: main-agent orchestrator and stage gate owner; states
  when to use a subagent (every producing, predicting, comparing, and
   verifying step) and when not to (talking to the person and running
   deterministic CLI commands), and keeps the main agent's
  context small: it passes each subagent only a card ID, and subagents return
  one line.
- `persona-interview`: main agent poses questions that each test several
  hypothetical situations across profiles, seeded by the questionnaire
  categories, dispatches each wave of background cards at once, and records
  resumable notes in one shared interview that feeds every profile; compilation writes
  `human_profile.md`.
- `persona-evidence`: background producer subagent splits an answer into
  evidence, extends it from memories and past sessions, places it in
  situations, and raises new ones.
- `situation-predict`: background subagent predicts the person's answer for
  one situation a posed question tests, before seeing it.
- `situation-compass`: seeds situations from questionnaire categories; verifier
  subagents compare predictions with an answer, compile and grade each compass
  or set it aside, and record the viability verdict.
- `blind-test`: case writer, blind predictors (compiled outputs only, or a
  control with no knowledge of the person), blind judge, independent
  reviewer of misses, and (after a recompile diagnosis) independent author of
durable adjustments plus independent reviewer of their artifact coverage.
- `persona-compile`: ensemble compile subagent creates profile and alignment
  artifacts.
- `skill-enhance`: bounded subagent proposes a validated revision to one
  shipped skill.
- `cognitive-assistant-cli`: companion guidance for running the workflow CLI
  (`next`, `doctor`, and the stage commands).

Workflow card prompts live in `profiles/workflow/`. The `next` command fills
their placeholders from profile, note, and ledger state. A subagent's filled
prompt is written to `$CA_HOME/cards/` and read with `python -m core card ID`;
every subagent prompt ends by asking for one line back. Workflow skills live
only in `.agents/skills/`; shipped workflow skills remain in
`workspaces/skills/workflow/`.
