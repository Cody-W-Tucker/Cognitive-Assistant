# Cognitive-Assistant

Cognitive-Assistant preserves the reason behind persona changes so a person's
guidance survives the next model. See [STRATEGY.md](STRATEGY.md).

## Run it in a harness

Load loop skills from `.agents/skills/` and shipped skills from
`workspaces/skills/` (also available through the flake's
`lib.artifacts.skills`). `persona-workflow` orchestrates the process, delegates
bounded stages to subagents, and gates each stage with the CLI doctor.

The stdlib-only CLI makes no model calls. It manages evidence and situation
ledgers, prepares and synthesizes ensemble compile runs, renders the alignment
spec, reviews and diffs shipped skills, and gates process stages. Run
`python -m core --help` (or installed `ca --help`) for all commands.

## Flake outputs

The flake provides `packages.ca` (also `default`), `packages.turn-check`,
`checks`, `devShell`, and `lib.artifacts`. Downstream flakes can consume
`lib.artifacts.skills`, `.alignment`, profile human profiles and operational
tool specs without regenerating them.

See [Getting Started](docs/Getting-Started.md) and the
[documentation index](docs/README.md).
