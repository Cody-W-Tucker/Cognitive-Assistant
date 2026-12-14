---
name: playbook-update
description: Move this project to a newer playbook version and bring it back to the playbook's standards, treating every new finding as part of the update.
disable-model-invocation: true
---

# Update

A playbook update brings new and changed lessons; the project is not updated until it meets them.

## Before you start

Confirm the project is in Git, the working tree is clean, and the checks pass at the current playbook version.
If they do not, fix that first in its own change, so the update shows only what the new version changed.

## Move the lock

Note the old revision's `lastModified` from `flake.lock`, then run `nix flake update playbook` and change nothing else.
Read what changed in the playbook between the old and new revisions: new lessons, changed messages, retired checks.
When a change needs every project to act, the playbook ships an update note for it in its `updates` directory, named by date; apply every note dated after the old revision, in order.

## Reconcile the rule choices

The starter rules run from the locked playbook, so moving the lock already brought in every new and changed rule for the languages `checks/playbook.yml` names.
What the project tracks is its choices about them, and those an update never overrides:

```sh
nix run --inputs-from . playbook#playbook-rules -- status
```

Show the person each row that asks for a decision and apply what they choose:

- A taken copy the playbook changed (`behind`): `take <id>` brings in the new version, `keep <id>` stays on this one, or `drop <id>` runs the playbook's from now on.
- A taken copy changed on both sides (`diverged`): merge the playbook's change into it by hand, then `keep <id>`.
- A taken copy switched off here that the playbook changed (`disabled-behind`): check the reason still holds against the change, then `keep <id>`.
- A rule switched off that the playbook changed (`off-behind`): read the new rule in the playbook's `checks/rules` at the locked revision, check the recorded reason still holds against it, then `off <id> <reason>` again, which records the new version, or `on <id>` to run it.
- A retired rule (`retired`, `off-retired`): delete the copy and its tests or remove its `metadata.playbook` to keep it as the project's own; for an `off` line, `on <id>` removes it.
- A new language here (`missing`): `add <language>`, or leave it out.

`keep` records that the copy is reconciled with the new version, so the doctor stops reporting it.

## Meet the new version

Run `nix flake check` and `playbook-lint`, and fix every new finding in the code; none is switched off.
Then repeat the steps of `playbook-bootstrap` the change touches, following their guides in its `references` directory:

- New tools or changed wiring: run the doctor and follow `wire.md`.
- New lessons or new languages in the project: `fit.md`.
- A lesson that now catches comments already in the project: `no-comments.md`.

## Prove it

Run `nix flake check` and the project's pipeline from a clean worktree.
Report the old and new revisions, what changed in the playbook, and what the project changed to meet it.
A person approves the update; this session does not.
