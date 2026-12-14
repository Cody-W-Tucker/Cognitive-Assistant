# Tests are not proof; workarounds carry the only tests

A passing test no longer counts as proof that a change is right. A change is proven by driving the scenario its user meets, and the run is the evidence. The one test the playbook asks for is a workaround's probe, which fails the day the upstream breakage stops reproducing. The agent shell now also carries a baseline runtime, so a project's dev shell holds only what the project adds.

## Apply it

1. Run the tests step of `playbook-bootstrap` (`references/tests.md`): account for every test outside `checks/tests` as `deleted`, `scenario` or `probe`, and put the ledger in the change.
2. Give each `playbook.workarounds` entry a `breaks` line saying what goes wrong without it.
3. Where a breakage reproduces in a build sandbox, give its workaround a `probe`, the program that exits 0 while the breakage reproduces and 1 once it does not, and merge `inputs.playbook.lib.workaroundProbes self.nixosConfigurations` into each system's `checks`.
4. With `programs.playbook.shell` enabled, remove from the default dev shell any tool the baseline runtime already provides (Bash, the core utilities, Git, jq, ripgrep, Python, Node.js).
5. Run `playbook-doctor`.
