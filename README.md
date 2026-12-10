# Cognitive-Assistant

Cognitive-Assistant preserves the reason behind persona changes so a person's
guidance survives the next model. See [STRATEGY.md](STRATEGY.md).

## Run it in a harness

Load Agent Skills from `workspaces/skills/` or use the flake's
`lib.artifacts.skills`. The harness agent uses three workflow skills:

- `persona-interview` creates profile evidence.
- `situation-compass` investigates and records situations.
- `persona-compile` turns profiles and eligible situations into persona
  artifacts.

The CLI has two main functions: `python -m core doctor` reports what is missing
or stale and suggests the next step; `python -m core situation ...` manages the
append-only evidence ledger and downstream handoff. The same CLI is packaged as
`ca`.

## Flake outputs

The flake provides `packages.ca` (also `default`), `packages.turn-check`,
`checks`, `devShell`, and `lib.artifacts`. Downstream flakes can consume
`lib.artifacts.skills`, `.alignment`, profile human profiles and operational
tool specs without regenerating them.

See [Getting Started](docs/Getting-Started.md) and the
[documentation index](docs/README.md).
