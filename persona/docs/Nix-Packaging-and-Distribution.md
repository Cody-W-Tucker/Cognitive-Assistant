# Nix Packaging and Distribution

The flake provides:

- `packages.ca` and `packages.default`: the `ca` CLI.
- `packages.ca-workflow`: the PsychoScript workflow driver, with Node and a
  Python worker packaged together. Run from the writable checkout, or use
  `CA_REPO` to pick the checkout receiving notes and artifacts.
- `packages.turn-check`: the harness turn check.
- `packages.langfuse-push`: pushes tracked prompts and skills to Langfuse as new versions (`--list` is offline, `--dry-run` is read-only, `--label dev` is for local experiments).
- `packages.after-merge`: runs `langfuse-push` from the merged checkout; the playbook `project finish` runs it when the flake exposes it.
- `lib.artifacts`: shipped skills, compiled alignment artifacts, profiles and
  operational tool specs.
- `checks`: project checks, including `langfuse`, which verifies artifact discovery and the production push guards.
- `devShell`: development tools and dependencies.

`lib.artifacts.skills` exposes names, flat skill content and categorized
content. `lib.artifacts.alignment` exposes `spec`, `translationLayer` (SOUL)
and `interactionPosture`. Profile outputs include human profiles; operational
outputs include tool specs. Loop skills are stored separately in
`.agents/skills/` and are not part of the shipped skill store.

Enter the development environment with `nix develop`. Downstream flakes can
read artifacts with `builtins.readFile` or reference their store paths.
