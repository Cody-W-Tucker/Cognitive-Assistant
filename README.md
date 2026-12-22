# Cognitive-Assistant

Cognitive-Assistant holds the methods and operations for creating, evaluating
and improving how agents work. See [STRATEGY.md](STRATEGY.md).

The generated products live downstream: the playbook product in
[dev-templates](https://github.com/Cody-W-Tucker/dev-templates), personal
harness configuration in each person's system configuration, and finished
persona artifacts in their public-by-choice prompts repository. This repository
consumes `dev-templates` as its `playbook` flake input for its own development,
forwarding only the narrow integration packages `langfuse` and `project` and
providing `turn-check` for its own use; the rest of the playbook product stays
downstream.

## Persona

Its persona layer preserves the reason behind persona changes so a person's
guidance survives the next model; see [STRATEGY.md](STRATEGY.md).

Ask the agent to start, resume, or replay your persona interview. The
`persona-interview` skill runs each situation through the shared `interview`
loop toward completion or a blocker.

Operators: load `persona-interview` from `.agents/skills/` and run it from a public
prompts repository, which receives everything the interview produces (see
[Workspaces](docs/src/persona/workspaces.md)). It delegates bounded work to subagents and
gates each stage with the CLI doctor; the legacy `ca-workflow` driver
remains available. See [Getting Started](docs/src/persona/getting-started.md).

The stdlib-only CLI makes no model calls. It manages evidence and situation
ledgers, prepares and synthesizes ensemble compile runs, renders the alignment
spec, reviews shipped skills, and gates process stages. Run
`python -m core --help` in the root development shell (or installed `ca --help`) for all commands.

## Where to find things

| Looking for | Place |
| --- | --- |
| The skill that runs the persona interview | `.agents/skills/persona-interview/` |
| Instructions a persona worker receives | `persona/worker-prompts/` |
| Compiled persona, persona skills, specialist bot profiles, and agent context intents (universal and personal) | the public-by-choice prompts repository |
| Methods and skills for creating and improving a playbook | `playbook/` guidance; `playbook-*` skills in `.agents/skills/` |
| The playbook product (templates, rules, checks, skills for working in a project) | the [dev-templates](https://github.com/Cody-W-Tucker/dev-templates) repository, consumed here as the `playbook` input |
| Reusable harness integration glue | `harness/` |
| Personal harness settings, hooks, skills and wiring | the system configuration |
| Lint rules and checks for this repository | `checks/` |
| Persona stage gates | `persona/core/doctor.py` |
| Finding what becomes possible by connecting people, tools or workflows | `.agents/skills/boundary/` |
| Investigating whether an agent capability helps | `.agents/skills/research/` |
| Finding an ability one intervention away | `.agents/skills/capability/` |
| Preparing deterministic research evidence | `langfuse/research.py` (`ca-research`) |
| Testing a fix for something you noticed | `.agents/skills/experiment/`, `langfuse/experiment.py` |
| Publishing prompts, and the trace plugins | `langfuse/` |

## Flake outputs

The root flake exposes Cognitive-Assistant's own outputs plus the narrow
integration packages from `dev-templates`. See
[Nix Packaging](docs/src/nix-packaging.md) for `ca`, `ca-workflow`,
`interview`, `interview-opencode`, `ca-research`, the Langfuse packages,
`turn-check`, `langfuse`, `project`, `lib.interviewOpenCode`, and
`lib.mkArtifacts` and `lib.mkContext` used by prompts repositories.

Take the playbook directly from `dev-templates`; this repository uses it as a
locked input for its own checks and does not re-export its templates, skills
or harness modules.

See [Getting Started](docs/src/persona/getting-started.md) and the
[documentation index](docs/src/index.md).
