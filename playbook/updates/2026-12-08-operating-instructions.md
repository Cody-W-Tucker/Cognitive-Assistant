# AGENTS.md carries the delivery route

The delivery instructions live in one place, `starter/agents/AGENTS.md`, and `playbook-agents init` seeds them into a project's `AGENTS.md` once, at the first dev shell open, before `## Reporting` or at the end.
The section says the pull request route is the default, its worktree is created with `project start` before the first edit, `project ship` submits the committed branch to No Mistakes, and `project finish` merges the exact reviewed head only when the person authorizes it; a direct commit to the default branch happens only when the person asks for it.
The project owns its copy afterwards, like the seeded rules.

## Apply it

1. Open the project's dev shell, whose hook runs `playbook-agents init`; without one, run `nix run --inputs-from . playbook#playbook-agents -- init`.
2. Keep what the project already says about its own workflow; `init` does nothing once `## Making changes` is in `AGENTS.md`.
3. Check that the `project` command is on `PATH`; when it is not, run it as `nix run --inputs-from . playbook#project -- <command>`.
