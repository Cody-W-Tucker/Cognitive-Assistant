# Harness integration glue

`harness/` holds the reusable pieces a system configuration imports to give
coding agents shared context and evaluation. It holds no machine roles, paths,
secrets, service addresses, or personal client preferences; those stay in the
host's system configuration.

`context.json` declares the shared universal intents, each with one file in
`context/`. `context.nix` is `lib.mkContext`: pass it the root of a prompts
repository, which declares its own intents and client prompt lists, and it
composes each prompt from the repository's intents and these universal ones.
Langfuse versions every intent, so change one at a time and compare traces by
its version. The universal intents stay here; a person's intents live in their
public prompts repository.

`experiment.nix` and `langfuse.nix` are Home Manager modules for evaluation,
exported as `lib.harness.experiment` and `lib.harness.langfuse`;
`otel.nix` is the NixOS `lib.harness.otel` module (see Nix Packaging in the
manual); `lib.mkContext` exposes `context.nix`.
`experiment` takes the prompts repository path for experiment records and
installs the `experiment` command. It counts patterns in Langfuse and records
before-and-after changes. The [experiment](../.agents/skills/experiment/SKILL.md)
and [research](../.agents/skills/research/SKILL.md) skills belong to the
checkout so agents use the methods from the branch they are working on.

`langfuse.nix` takes the packaged Claude Code Langfuse plugin and enables
tracing in OpenCode, Pi and Claude Code using the Langfuse OpenCode plugin
packaged by this repository. Hosts supply service credentials through their
environment files. Keep command names, skill paths and tool names stable
across migrations, and check what reaches the agent against the versions
published by `langfuse/`.
