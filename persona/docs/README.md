# Documentation

The project purpose and constraints are in [STRATEGY.md](../STRATEGY.md).
Cognitive-Assistant runs inside a harness: `.agents/skills/` runs and gates the
loop, while the CLI manages evidence and situation ledgers, ensemble compile
preparation and synthesis, alignment-spec rendering, skill review and diff,
and stage health. The CLI makes no model calls.

Start with [Overview](Overview.md), then [Getting Started](Getting-Started.md).

| Page | What it covers |
| --- | --- |
| [Overview](Overview.md) | The interview, situation, compile, blind-test validate, and doctor flows |
| [Getting Started](Getting-Started.md) | Harness setup and workflow scenarios |
| [CLI Reference](CLI-and-Command-Reference.md) | Evidence, situations, compile, persistent adjustments, blind test, alignment spec, skills, doctor and profile commands |
| [Layer Profiles](Layer-Profiles.md) | Profile metadata and adding a profile |
| [Skills System](Skills-System.md) | Skill store and workflow skills |
| [Alignment Artifacts](Alignment-Artifacts.md) | Compiled artifacts and freshness stamp |
| [Workspaces](Workspaces-and-Generated-Artifacts.md) | Repository outputs and runtime ledger |
| [Situations and Compass](Situations-and-Compass.md) | Evidence schema, semantic grades and handoff |
| [Nix Packaging](Nix-Packaging-and-Distribution.md) | Flake outputs and downstream use |

Decisions: [Python runtime](decisions/python-runtime.md),
[harness-native design](decisions/harness-native.md),
[interview row coverage](decisions/interview-row-coverage.md),
[semantic compass grading](decisions/semantic-compass-grading.md),
[interview and situation discovery loop](decisions/interview-situation-loop.md),
[one interview for every profile](decisions/shared-interview.md),
[parallel interview turns](decisions/parallel-interview.md),
[blind test of the compiled outputs](decisions/blind-soul-test.md),
[persistent adjustments](decisions/persistent-adjustments.md),
[evidence-derived stance](decisions/evidence-derived-stance.md),
[lean main-agent context](decisions/lean-main-context.md), and
[interview notes written through the CLI](decisions/interview-notes-commands.md).
