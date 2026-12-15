# Nix Packaging and Distribution

The flake provides:

- `packages.ca` and `packages.default`: the `ca` CLI.
- `packages.ca-workflow`: the PsychoScript workflow driver, with Node and a
  Python worker packaged together. Run from the writable checkout, or use
  `CA_REPO` to pick the checkout receiving notes and artifacts.
- `packages.turn-check`: the harness turn check.
- `packages.langfuse-push`: pushes tracked prompts and skills to Langfuse as new versions (`--list` is offline, `--dry-run` is read-only, `--label dev` is for local experiments).
- `packages.langfuse-opencode`: the pinned OpenCode V2 exporter with version
  attribution. Configure its `lib/langfuse-opencode` directory as the plugin
  instead of loading a second exporter. A successful production push refreshes
  `$XDG_CACHE_HOME/cognitive-assistant/langfuse-versions.json` (default cache
  `~/.cache`) on the machine that ran it. Run `nix run .#after-merge` from
  the clean, merged checkout to populate or refresh that machine's cache.
  It contains version numbers and hashes scoped to the server and project.
  Generations and skill loads link only installed skills matching the published
  files. Matching system instructions appear in generation metadata; the
  single prompt link prefers `agents/root`. Missing or stale entries leave
  the corresponding versions unreported. Check a generation's Preview > Skills
  and the skill version's Usage tab after a successful skill call.
- `packages.after-merge`: runs `langfuse-push` from the merged checkout; the playbook `project finish` runs it when the flake exposes it.
- `lib.artifacts`: shipped skills, compiled alignment artifacts, profiles and
  operational tool specs.
- `lib.harness`: the coding agent Home Manager modules (shared context, skills,
  hooks, memory and session search). See [Harness configuration](../../harness/STRATEGY.md)
  for the split between agent settings and system services.
- `checks`: project checks, including `langfuse`, which verifies artifact discovery, the production push guards, and prompt-version attribution.
- `devShell`: development tools and dependencies.

`lib.artifacts.skills` exposes names, flat skill content and categorized
content. `lib.artifacts.alignment` exposes `spec`, `translationLayer` (SOUL)
and `interactionPosture`. Profile outputs include human profiles; operational
outputs include tool specs. Loop skills are stored separately in
`.agents/skills/` and are not part of the shipped skill store.

Enter the development environment with `nix develop`. Downstream flakes can
read artifacts with `builtins.readFile` or reference their store paths.
