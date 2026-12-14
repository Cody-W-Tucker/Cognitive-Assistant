# Projects own their rules

Commit `checks/sgconfig.yml` to run only the project's own rules and tests, even if it later deletes them all. Until then, lint keeps its upstream fallback.

## Apply it

1. Copy the rules for the project's languages in:

   ```sh
   nix run --inputs-from . playbook#playbook-rules -- add
   ```

2. Keep existing rules in `checks/rules` and put rule tests in `checks/tests`. Commit those files and the generated `checks/sgconfig.yml`.
3. Run `playbook-lint`, `nix flake check`, and `playbook-doctor`.

## What changes for the project

- To switch a rule off, set `severity: off` and give `metadata.disabled` a reason; `playbook-lint` refuses one without the other.
- To drop a rule, delete it with its tests.
- A later update offers only the rules the playbook changed, and leaves every other copy alone; see `playbook-update`.
- A change worth every project goes home through `playbook-request-feature`, with `playbook-rules diff <id>`.
