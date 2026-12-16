# Nix Packaging and Distribution

The flake provides:

- `packages.ca` and `packages.default`: the `ca` CLI.
- `packages.ca-workflow`: the PsychoScript workflow driver, with Node and a
  Python worker packaged together. Run from the prompts repository, or use
  `CA_REPO` to pick the one receiving artifacts.
- `packages.turn-check`: the harness turn check.
- `packages.langfuse-push`: pushes tracked prompts and skills to Langfuse as new versions (`--list` is offline, `--dry-run` is read-only, `--label dev` is for local experiments). A prompts repository passes `--source NAME`, which names its root instructions `agents/NAME` and keeps its entries in the version cache separate from the library's, and `--library PATH` when its prompts compose the library's intents. That path is the locked flake input, an immutable copy of committed files without git data; the prompts repository's `flake.lock` records its commit.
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
  OpenCode combines instruction files into one block, so attribution checks
  their named headers and current contents; it also checks the running skill
  body because on-disk updates can differ from what the harness has loaded.
  Since Langfuse permits one prompt link per generation, all matching versions
  are also recorded in metadata.

  OpenCode sets up the plugin per location but each setup hears every session.
  The shared client and shared version snapshots keep each call to one record.
  A step can start before its context hook, and the prior generation can end
  after the next hook starts, so attribution uses the final snapshot and retains
  the previous one until replaced. Invalid tool input must not interrupt the
  exporter, and an unavailable or invalid cache must not block model requests.
  The upstream bundle patch uses exact, single matches and fails if the pinned
  bundle changes instead of silently patching the wrong code.
- `packages.experiment`: counts a conversation pattern in Langfuse, and records and measures a change before and after. Records go to `experiments/` in the prompts repository (`$CA_REPO`). The `experiment` skill in `harness/skills/` drives it.
- `packages.after-merge`: runs `langfuse-push` from the merged checkout; the playbook `project finish` runs it when the flake exposes it.
- `lib.mkArtifacts`: takes the root of a prompts repository and returns its SOUL
  and skills.
- `lib.mkContext`: takes the root of a prompts repository and returns the text each coding agent client receives.
- `lib.harness`: the coding agent Home Manager modules (shared context, skills,
  hooks, memory and session search). See [Harness configuration](../../harness/STRATEGY.md)
  for the split between agent settings and system services.
- `checks`: project checks, including `langfuse`, which verifies artifact discovery, the production push guards, prompt-version attribution, and experiment pattern counting with its record lifecycle.
- `devShells.default`: development tools and dependencies.

The root flake also exposes the playbook's outputs, built by
`playbook/nix/outputs.nix`: its `packages`, `checks` (each prefixed
`playbook-`), `templates`, `skills`, `homeManagerModules`, `nixosModules`,
and the playbook dev shell at `devShells.playbook`. `packages.default` stays
the `ca` CLI, so the playbook tool ships as `project`, not `default`.
See [the playbook architecture](playbook/architecture.md) for what each
playbook output does.

In its result, `soul` is the path of `SOUL.md`, and `skills` exposes `names`,
`files` (each skill's text) and `directory`. The loop skill is stored separately in
`.agents/skills/` and is not part of the shipped skill store.

Enter the development environment with `nix develop`. Downstream flakes can
read artifacts with `builtins.readFile` or reference their store paths.
