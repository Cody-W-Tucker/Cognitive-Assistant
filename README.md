# Cognitive-Assistant

Cognitive-Assistant is the one place everything that shapes how agents work
is built, shipped and evaluated. See [STRATEGY.md](STRATEGY.md).

Its persona layer preserves the reason behind persona changes so a person's
guidance survives the next model; see [persona/STRATEGY.md](persona/STRATEGY.md).

## Run it in a harness

Ask the agent to start, resume, or replay your persona interview. The
`persona-interview` skill runs the workflow through completion or a blocker.

Operators: load `persona-interview` from `.agents/skills/` and shipped skills from
`persona/workspaces/skills/` (also available through the flake's
`lib.artifacts.skills`). `persona-interview` runs the workflow driver,
delegates bounded work to subagents, and gates each stage with the CLI doctor.
See [Getting Started](persona/docs/Getting-Started.md) for the driver and message budget.

The stdlib-only CLI makes no model calls. It manages evidence and situation
ledgers, prepares and synthesizes ensemble compile runs, renders the alignment
spec, reviews shipped skills, and gates process stages. Run
`python -m core --help` in the root development shell (or installed `ca --help`) for all commands.

## Flake outputs

`lib.harness` provides the coding agent configuration used by Home Manager.
See [Harness configuration](harness/STRATEGY.md) for the module inputs and
the split between agent settings and system services.

See [Nix Packaging](persona/docs/Nix-Packaging-and-Distribution.md) for the flake
outputs. Downstream flakes can consume
`lib.artifacts.skills`, `.alignment`, profile human profiles and operational
tool specs without regenerating them.

See [Getting Started](persona/docs/Getting-Started.md) and the
[documentation index](persona/docs/README.md).
