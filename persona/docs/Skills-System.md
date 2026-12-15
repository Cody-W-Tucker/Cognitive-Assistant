# Skills System

Persona skills live in two places with different jobs:

- `.agents/skills/persona-interview/SKILL.md` runs this repository's persona
  loop. It is the only loop skill: workers get their instructions from a card
  (see [Worker cards](#worker-cards)).
- `persona/workspaces/skills/<group>/<slug>/SKILL.md` contains skills delivered for
  downstream agent use. The flake's `lib.artifacts.skills` lists this store.

Shared coding-agent skills live separately in `harness/skills/` and are installed
by the Home Manager configuration; see [Harness configuration](../../harness/STRATEGY.md).

Each shipped skill in `persona/workspaces/skills/` requires `name` and a `description`
that starts with "Use " and states when to load the skill (enforced by
`persona/core/skill_engine.py`). The description is what a harness reads to decide
whether to load a skill, so it carries the trigger; the body says what to do.

Optional `invocation: agent|human` defaults to `agent`;
human-invoked skills must also set `disable-model-invocation: true`. Optional
`tool: <name>` identifies operational tool skills in the shipped store.

## Worker cards

`persona-interview` runs the workflow driver and dispatches each task to a
fresh subagent with a card ID. The subagent runs `python -m core card ID`,
which prints its complete instructions. A worker needs no skill; a rule a
worker must follow belongs in its card prompt.

Card prompts live in `persona/profiles/workflow/`, with their purposes listed in
its [README](../profiles/workflow/README.md). The workflow fills their
placeholders from profile, note and ledger state and writes the result to
`$CA_HOME/cards/`. Each card has a role, set in `persona/core/work_cards.py`:

| Role | Work |
| --- | --- |
| `evidence` | Split an answer into evidence and place it in situations |
| `predict` | Predict an answer before seeing it |
| `compass` | Seed situations, compare predictions, compile a compass, judge readiness |
| `compile` | Draft and synthesize profiles and alignment artifacts; receives active adjustments |
| `blind` | Write, predict, judge and diagnose blind cases; write and review adjustments |
| `skill` | Repair or enhance one shipped skill |

`evidence`, `predict`, `compass` and `blind` cards carry an `Author:` ID, which
the CLI uses to reject a verifier that produced what it verifies.
Workflow skills live only in `.agents/skills/`; there is no shipped `workflow/`
category in `persona/workspaces/skills/`.
