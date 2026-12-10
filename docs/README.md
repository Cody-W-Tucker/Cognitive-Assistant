# Cognitive Assistant documentation

What the project is for is in [STRATEGY.md](../STRATEGY.md). The project runs
inside an agent harness and does not become one: the harness agent gathers and
presents context through the `persona-interview` and `situation-compass`
skills, and this repo keeps the persona artifacts, the bootstrap pipeline, and
the situation ledger it hands downstream.

Start with the Overview, then Getting Started. Each topic has one page.

| Page | What it covers |
| --- | --- |
| [Overview](Overview.md) | What CA builds, the bootstrap/runtime split, repository layout, glossary |
| [Getting Started](Getting-Started.md) | Dev shell, model configuration, first build, health check, workflow verification |
| [CLI and Command Reference](CLI-and-Command-Reference.md) | Every `python -m core` command: flags, inputs, outputs |
| [Layer Profiles](Layer-Profiles.md) | `LayerProfile`, the existential and operational profiles, corpus ingestion, question answering, adding a profile |
| [Skills System](Skills-System.md) | The skill store, `build-skills`, `enhance-skill`, imported skills |
| [Alignment Artifacts](Alignment-Artifacts.md) | Bootstrap SOUL, interaction posture, alignment spec |
| [Workspaces and Generated Artifacts](Workspaces-and-Generated-Artifacts.md) | Where every file lives: repo workspaces and CA home runtime state |
| [Situations and Compass](Situations-and-Compass.md) | The situation ledger, compass record schema, grade rubric, `situation` commands, downstream handoff |
| [Nix Packaging and Distribution](Nix-Packaging-and-Distribution.md) | Flake packages, modules, `lib.artifacts`, dev shell |
| [Projection Experiments](Projection-Experiments.md) | Langfuse review queue and A/B experiment workflow |

Related READMEs outside `docs/`: `profiles/README.md`,
`profiles/alignment/README.md`, `workspaces/skills/README.md`.

Decisions are recorded in [Python runtime decisions](decisions/python-runtime.md)
and [Run inside the harness](decisions/harness-native.md).
