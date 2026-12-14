# The baseline runs from the store

The starter rules no longer get copied into a project. They run from the playbook version the project locks, and the project commits only its choices about them in `checks/playbook.yml`:

```yaml
languages:
  - bash
  - nix
off:
  no-checker-suppression-bash:
    reason: "the reason this project does not want it"
    playbook: 0123456789abcdef
```

`playbook-rules off <id> <reason>` writes each `off` entry with the hash of the rule it switched off, so `playbook-rules status` and the doctor report `off-behind` once the locked playbook changes that rule; running `off` again with the reason, once it still holds, records the new version.

- `playbook-lint`, `playbook-lsp`, the turn check and the comment ledger load the named baseline, minus what is off or taken, plus the project's own rule directories.
- Moving the lock brings the baseline's new and changed rules with it; `playbook-rules export` and `update --since` are gone.
- `checks/rules` holds only the rules the project learned and the copies it took with `playbook-rules take <id>` to change; a taken copy runs instead of the playbook's, and `playbook-rules status` shows when the playbook changed it since.
- `playbook-rules off <id> <reason>` and `on <id>` replace `severity: off` on a copy; `playbook-lint` refuses an `off` line without a reason, or one naming a rule the playbook no longer has.
- A project with `checks/sgconfig.yml` and no `checks/playbook.yml` keeps running only its own copies until it migrates, and the doctor fails until it does.

## Apply it

1. Update the playbook input.
2. Move the project off copies:

   ```sh
   nix run --inputs-from . playbook#playbook-rules -- migrate
   ```

   It deletes every copy unchanged here, with its tests; turns every copy switched off here into an `off` line with its `metadata.disabled` reason; keeps every copy changed here as a taken copy; and switches off, with a reason saying so, any playbook rule for a named language the project did not carry, so nothing new turns on in this step.
   It deletes `checks/sgconfig.yml` when no rules are left and the file is the one the playbook seeded.
3. Show the person the `off` lines that say `not carried when this project moved off copies`: each was a rule the project never took. Turn on the ones they want with `playbook-rules on <id>`, and give the rest a real reason.
4. Run `playbook-lint`, `nix flake check` and `playbook-doctor`, fix any new finding in the code, and commit the deletions with `checks/playbook.yml`.
