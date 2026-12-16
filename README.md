# Cognitive-Assistant

Cognitive-Assistant is the one place everything that shapes how agents work
is built, shipped and evaluated. See [STRATEGY.md](STRATEGY.md).

Its persona layer preserves the reason behind persona changes so a person's
guidance survives the next model; see [persona/STRATEGY.md](persona/STRATEGY.md).

## Run it in a harness

Ask the agent to start, resume, or replay your persona interview. The
`persona-interview` skill runs the workflow through completion or a blocker.

Operators: load `persona-interview` from `.agents/skills/` and run it from a private
prompts repository, which receives everything the interview produces (see
[Workspaces](docs/src/persona/workspaces.md)). `persona-interview` runs the workflow driver,
delegates bounded work to subagents, and gates each stage with the CLI doctor.
See [Getting Started](docs/src/persona/getting-started.md) for the driver and message budget.

The stdlib-only CLI makes no model calls. It manages evidence and situation
ledgers, prepares and synthesizes ensemble compile runs, renders the alignment
spec, reviews shipped skills, and gates process stages. Run
`python -m core --help` in the root development shell (or installed `ca --help`) for all commands.

## Where to find things

| Looking for | Place |
| --- | --- |
| The skill that runs the persona interview | `.agents/skills/persona-interview/` |
| Instructions a persona worker receives | `persona/worker-prompts/` |
| Compiled persona, persona skills, and personal agent context | the private prompts repository |
| Skills for checks, lessons and workarounds | `playbook/skills/` |
| Shared skills and universal intents every coding agent gets | `harness/skills/`, `harness/context/` |
| Starter lint rules any project can take | `playbook/checks/rules/` |
| Lint rules and checks for this repository | `checks/` |
| Persona stage gates | `persona/core/doctor.py` |
| Project wiring checks | `playbook/scripts/doctor.sh` |
| Testing a fix for something you noticed | `harness/skills/experiment/`, `langfuse/experiment.py` |
| Publishing prompts, and the OpenCode trace plugin | `langfuse/` |
| Enabling tracing in a harness | `harness/langfuse.nix` |
| The Langfuse query CLI and its skill | `playbook/nix/packages/langfuse.nix` |
| Project templates | `playbook/src/` |

## Flake outputs

The root flake holds every output. A project takes the playbook with
`playbook.url = "github:Cody-W-Tucker/Cognitive-Assistant"`.

`lib.harness` provides the coding agent configuration used by Home Manager.
See [Harness configuration](harness/STRATEGY.md) for the module inputs and
the split between agent settings and system services.

See [Nix Packaging](docs/src/nix-packaging.md) for the flake
outputs. A prompts repository passes its root to `lib.mkArtifacts` to
expose its SOUL and skills, and to `lib.mkContext` to compose each
client's context from the library's universal intents and its own.

See [Getting Started](docs/src/persona/getting-started.md) and the
[documentation index](docs/src/index.md).
