# Documentation

The project purpose and constraints are in [STRATEGY.md](../STRATEGY.md).
Cognitive-Assistant runs inside a harness: skills guide the agent, while the
CLI keeps a situation ledger and diagnoses missing or stale inputs.

Start with [Overview](Overview.md), then [Getting Started](Getting-Started.md).

| Page | What it covers |
| --- | --- |
| [Overview](Overview.md) | The interview, situation, compile and doctor flows |
| [Getting Started](Getting-Started.md) | Harness setup and workflow scenarios |
| [CLI Reference](CLI-and-Command-Reference.md) | Current `doctor`, `situation` and profile-list commands |
| [Layer Profiles](Layer-Profiles.md) | Profile metadata and adding a profile |
| [Skills System](Skills-System.md) | Skill store and workflow skills |
| [Alignment Artifacts](Alignment-Artifacts.md) | Compiled artifacts and freshness stamp |
| [Workspaces](Workspaces-and-Generated-Artifacts.md) | Repository outputs and runtime ledger |
| [Situations and Compass](Situations-and-Compass.md) | Evidence schema, grades and handoff |
| [Nix Packaging](Nix-Packaging-and-Distribution.md) | Flake outputs and downstream use |

Decisions: [Python runtime](decisions/python-runtime.md) and
[harness-native design](decisions/harness-native.md).
