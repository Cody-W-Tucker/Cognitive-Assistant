# Harness configuration

Change what a coding agent receives here. The system chooses where to run
it and supplies the packages, service addresses and secret files. Keep
machine roles, backups and service provisioning in the system configuration.
Session data and credentials never belong in this tree. Wrappers keep secrets out of process arguments by passing them through the environment or a config file, never expanded into argv.

The root flake exposes Home Manager modules under `lib.harness`. The consumer
imports its locked playbook Home Manager module and the `playbook` settings
here. The playbook implements the shell, checks and hooks once. `agents`
selects the shared context for each client; `runtime` adds command rewriting
and scopes environment files to the clients that need them. `skills` installs
each shared skill for Claude Code and the agents skill directory.

Keep the client configuration next to its tool. Supply the embedding
environment to `deja`, the service URL and whether the host runs local AI
to `hindsight`, whether the host runs local AI to `mcp`, and the packaged
Claude plugin to `langfuse` before importing those modules. Pass host facts
as these parameters: imported modules see only standard Home Manager
arguments, never the system's own host attributes. The modules use the
consuming system's Home Manager arguments and package overlays.
Keep command names, skill paths and tool names stable across migrations.

Compare the effective settings on each host when moving configuration.
Check what reaches the agent against the versions published by `langfuse/`.
