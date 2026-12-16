# Overview

The persona layer keeps persona-level translations and the evidence behind
them replayable across models. See [persona/STRATEGY.md](../../../persona/STRATEGY.md) for its purpose.

## Flow

```text
.agents/skills/persona-interview -> PsychoScript driver + Python worker -> worker subagents -> CLI stage gates
  interview -> evidence -> situations -> ensemble compile -> blind-test validate
  skills / alignment spec -----------------------> delivered artifacts

evidence ledger -> situation compass clusters -> handoff
```

The CLI makes no model calls. It manages evidence and situation ledgers,
prepares and synthesizes ensemble runs, renders the alignment spec, reviews
shipped skills, and gates stages through `doctor`. Situations below grade
2 stay out of handoff. The skill runs the driver within its message budget;
see [Getting Started](getting-started.md) for the budget and resume.

## Layout

- `.agents/skills/persona-interview/`: the skill that runs the loop.
- `persona/worker-prompts/`: the prompts worker cards are filled from.
- `persona/profiles/<name>/`: committed prompts, questionnaires, and process material.
- `persona/core/`: deterministic CLI operations, profile registry, paths, ledgers and doctor.
- `checks/`: project checks.

In the private prompts repository:

- `persona/workspaces/<profile>/`: delivered artifacts.
- `persona/workspaces/skills/`: shipped skills.
- `persona/workspaces/alignment/artifacts/`: compiled shared artifacts.

In `$CA_HOME`:

- `$CA_HOME/workspaces/`: interview and blind-test notes.
- `$CA_HOME/ledger/`: append-only ledgers (see [Situations and Compass](situations-and-compass.md)); compile run inputs.

See [Getting Started](getting-started.md) for the agent workflow.
