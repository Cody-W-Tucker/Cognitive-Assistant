# Tests

A passing test is read as proof that the change is right for the person who uses it, and it is not.
It freezes the behaviour of the day it was written, outlives its reason, and stalls the next refactor the way a comment does, while saying nothing about what the user meets.
What proves a change is driving it the way its user would, and the run of that scenario is the evidence; `playbook-verify` builds that check.

This step accounts for every test in the project.
The rule tests in `checks/tests` are not in it: they specify the checks themselves.

## Account for each one

List every test file and suite in a ledger in the change's description, each with one outcome:

- **`deleted`:** the default. It restates the code, pins a fragment, or guards a regression that was already fixed; the fix and the scenario that proved it are the record.
- **`scenario`:** what it meant to protect is something a user meets. Name the scenario that drives it, in a virtual machine, a browser or a sample run of real inputs, add it with `playbook-verify` if the project has none, and delete the test.
- **`probe`:** it reproduces a breakage upstream that a workaround covers. Make it that workaround's `probe`, the program that exits 0 while the breakage reproduces and 1 once it does not (see `playbook-workarounds`), so it fails the day upstream fixes it and the workaround can go.

Nothing else stays.
A test you are unsure about is `deleted`: if what it guarded matters, a scenario will show it breaking.

## Going forward

Prove a change by driving its scenario and putting what was driven, and what it showed, in the change.
Write a test only as a workaround's probe.
Once scenarios have shown how something behaves across changes, `playbook-extract` can turn what keeps holding into a check.

## Prove it

Every test in the project appears in the ledger with an outcome, each `scenario` names the check that now drives it, and each `probe` sits on a declared workaround.
`nix flake check` and the pipeline pass without the deleted tests.
