# Overview

Cognitive-Assistant keeps persona-level translations and the evidence behind
them replayable across models. See [STRATEGY.md](../STRATEGY.md) for its purpose.

## Flow

```text
persona-interview skill -> workspaces/<profile>/artifacts/human_profile.md
                                     |
                          persona-compile skill
                                     v
       SOUL.md, INTERACTION_POSTURE.md, profile skills, tool specs,
                              alignment_spec.md

situation-compass skill -> situation ledger -> compile / handoff
doctor command          -> missing or stale inputs and next skill
```

The harness agent gathers context and compiles artifacts; the CLI performs
deterministic situation bookkeeping and diagnostics. Situations below grade 2
stay out of handoff. Compile stamps let `doctor` detect when inputs have changed.

## Layout

- `core/`: CLI, profiles, paths, ledger and doctor.
- `workspaces/<profile>/`: profile artifacts and gitignored interview notes.
- `workspaces/skills/`: workflow and profile skills.
- `workspaces/alignment/artifacts/`: compiled shared artifacts.
- `$CA_HOME/ledger/`: append-only situation records.
- `checks/`: project checks.

See [Getting Started](Getting-Started.md) for the agent workflow.
