# Harnesses run the turn check from the system

The end-of-turn check and the language server are now wired once, by the system configuration, for every coding agent: Claude Code, Codex, OpenCode, Pi and Antigravity. Before this, a project carried a Claude Code `Stop` hook in `.claude/settings.json`, and no other harness ran the check.

`playbook-turn-check` now answers in one way for every harness: exit 1 with the report on stdout when the agent must act, exit 0 otherwise. It also reports new files git does not track in a flake project, because the flake cannot see them.

## Apply it

1. In the system's Home Manager configuration, import the playbook and enable it:

   ```nix
   {
     imports = [ inputs.dev-templates.homeManagerModules.default ];
     programs.playbook.enable = true;
   }
   ```

   Remove any hook or plugin the configuration wrote by hand for the same purpose, and any ast-grep language server entry it replaces.
2. In each project, delete the `Stop` hook whose command is `nix run .#turn-check` from `.claude/settings.json`, and the file if nothing else is left in it. With the module enabled, the hook would run the check twice.
3. Keep `packages.<system>.turn-check`. A project with its own end-of-turn check makes it a script that runs `playbook-turn-check` and its own check, and exits 1 with the combined report on stdout when either finds a problem.
4. Run `playbook-doctor`.

## What changes for the project

- The check runs only when the project differs from its upstream branch, and once per unchanged state, so a turn that changes nothing costs nothing.
- Nothing runs inside a No Mistakes pipeline, and nothing runs in a project without a `turn-check` package.
- The language server reads `checks/` when the project keeps it, a root `sgconfig.yml` otherwise, and reports nothing in any other project.
