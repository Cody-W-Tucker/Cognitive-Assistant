---
name: playbook-bootstrap
description: Bring this project up to the playbook's standards by wiring in its checks, fitting its lessons and accounting for every comment, then proving the result. For a newer playbook version, use playbook-update.
disable-model-invocation: true
---

# Bootstrap

This project takes the playbook as its `playbook` flake input; that is how this skill arrived.
Every command here runs `playbook#<tool>`, so when the input has another name, rename it first, as the start of `references/wire.md` shows.
Bootstrap brings the project to the playbook's standards so the agent works to them without being told.

## Before you start

Confirm the project is in Git and the working tree is clean.
Read this project's flake, its agent instructions and its pipeline configuration, so each step changes what is there instead of adding beside it.

## Steps

Each step has a guide in this skill's `references` directory; read it when you reach the step.

1. **Wire** (`references/wire.md`): run the doctor and fix what it reports, until the checks reach the agent from the flake to the end of each turn.
2. **Fit** (`references/fit.md`): decide which lessons apply to this kind of work, and fill the gaps the doctor reports.
3. **No comments** (`references/no-comments.md`): account for every comment, keep what it taught where the project records decisions, and delete it.
4. **Tests** (`references/tests.md`): account for every test; delete it, replace it with a scenario that drives what the user meets, or move it to the workaround whose breakage it reproduces.
5. **Integrate** (`references/integrate.md`): offer the person each integration the doctor offers, wire the ones they take, and hand their setup to a new session.

Do them in this order: the checks have to run before fitting can tell what fires, clearing comments leans on both, tests are weighed once comments no longer hold the code in place, and an integration is offered last so it lands on a project already at the playbook's standards.

## Prove it

The doctor exits 0, and `nix flake check` and the project's pipeline pass from a clean worktree.
Every finding is fixed in the code; none is switched off.
Report what each step did, the gaps filled or reported, the comment and test ledgers, and the integrations taken, each with its setup as the next session's work.
A person approves the result; this session does not.
