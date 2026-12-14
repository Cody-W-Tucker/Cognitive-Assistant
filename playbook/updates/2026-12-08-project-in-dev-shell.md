# project comes from the project's own playbook lock

The `project` command behaves as the playbook version it was built from, while the delivery route in a project's `AGENTS.md` comes from the playbook version the project locks.
A copy installed system-wide follows the system configuration's lock instead, so the two drift: a project can tell its agent to reattach with `project ship` while the installed command predates it.
Every template's dev shell now carries `project` from its `playbook` input, and the agent shell loads that dev shell for every command, so agents always run the version the project's instructions describe.
`playbook-doctor` reports a dev shell without it.

## Apply it

1. Add `inputs.playbook.packages.${system}.project` to the default dev shell's `packages`, beside `playbook-lint`.
2. Keep a system-wide `project` only for `project init` and `project new`, which run outside any project; inside one, the dev shell's copy comes first on `PATH`.
