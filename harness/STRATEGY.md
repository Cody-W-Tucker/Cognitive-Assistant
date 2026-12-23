# Harness integration glue

`harness/` holds the reusable pieces a system configuration imports to give
coding agents shared context and evaluation. It holds no machine roles, paths,
secrets, service addresses, or personal client preferences; those stay in the
host's system configuration.

`context.nix` is `lib.mkContext`: pass it the root of a prompts repository,
which declares its intents in `harness/context.json` (each with one file in
`harness/context/`), or the legacy root `context.json` and `context/`, and its
client prompt lists, and it composes each prompt from those intents. Langfuse
versions every intent, so change one at a time and compare traces by its
version. All context intents (both universal and personal) live in the downstream prompts repository, keeping this library stateless.

`experiment.nix` and `langfuse.nix` are Home Manager modules for evaluation,
exported as `lib.harness.experiment` and `lib.harness.langfuse`;
`otel.nix` is the NixOS `lib.harness.otel` module, and `default.nix`
also exports the operational skills as `lib.harness.skills` (see Nix
Packaging in the manual); `lib.mkContext` exposes `context.nix`.
`experiment` takes the prompts repository path for experiment records and
installs the `experiment` and `ca-research` commands. It counts patterns in
Langfuse and records before-and-after changes. The
[experiment](../.agents/skills/experiment/SKILL.md),
[research](../.agents/skills/research/SKILL.md),
[boundary](../.agents/skills/boundary/SKILL.md) and
[capability](../.agents/skills/capability/SKILL.md) skills belong to the
checkout so agents use the methods from the branch they are working on, and
`lib.harness.skills` exports them for a downstream NixOS harness to ship.

`langfuse.nix` takes the packaged Claude Code Langfuse plugin and enables
tracing in OpenCode, Pi and Claude Code using the Langfuse OpenCode plugin
packaged by this repository. Hosts supply service credentials through their
environment files. Keep command names, skill paths and tool names stable
across migrations, and check what reaches the agent against the versions
published by `langfuse/`.
