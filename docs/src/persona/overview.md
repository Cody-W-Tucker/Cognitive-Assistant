# Overview

The persona layer keeps persona-level translations and the evidence behind
them replayable across models. See [STRATEGY.md](../../../STRATEGY.md) for the repository vision and system map.

## Flow

```text
.agents/skills/persona-interview -> shared interview loop (interview skill + plugin/CLI) -> persona consumer tools
  held lesson -> evidence -> situations -> ensemble compile -> blind-test validate
  skills / SOUL -----------------------------------> delivered artifacts

evidence ledger -> situation compass clusters -> handoff
```

The CLI makes no model calls. It manages evidence and situation ledgers,
prepares and synthesizes ensemble runs, renders the alignment spec, reviews
shipped skills, and gates stages through `doctor`. Situations below grade
2 stay out of handoff. The skill runs each situation through the shared
interview loop and stops at the first working prediction; see
[Getting Started](getting-started.md) for the loop, workers, and resume. The
legacy `ca-workflow` driver remains available unchanged.

## Layout

- `.agents/skills/interview/`: the shared interview loop skill.
- `.agents/skills/persona-interview/`: the persona consumer of that loop.
- `interview/`: the loop and consumer tools behind the `interview` CLI.
- `persona/worker-prompts/`: the prompts worker cards are filled from.
- `persona/profiles/<name>/`: committed prompts, questionnaires, and process material.
- `persona/core/`: deterministic CLI operations, profile registry, paths, ledgers and doctor.
- `checks/`: project checks.

The public prompts repository holds the finished artifacts listed in [Workspaces](workspaces.md).

In `$CA_HOME`:

- `$CA_HOME/workspaces/`: interview notes, blind-test notes, and the artifacts being built.
- `$CA_HOME/ledger/`: append-only ledgers (see [Situations and Compass](situations-and-compass.md)); compile run inputs.

See [Getting Started](getting-started.md) for the agent workflow.
