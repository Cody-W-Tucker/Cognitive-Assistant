---
name: playbook-verify
description: Decide what proves a change right in this project and build that check into its pipeline, driving the change the way its user would. Use only when the person asks to set up or improve verification for a project, or when playbook-bootstrap finds behaviour a user meets that no scenario drives; never to approve a change you made.
disable-model-invocation: true
---

# Verify

Verification is not left to what a model learned in training.
Verify decides what proves a change right in this project and builds that check, right for this commit and right against the whole project.

## Before you start

The agent that does the work never approves it.
This skill builds the check; it does not pass judgment on a change this session made.
Public copy, spending and sending always wait for a person, whatever the check says.

Read the project's `AGENTS.md`, its flake, and its pipeline configuration.
Find out who uses what this project produces, and how they meet it.

## Decide what proves a change right

Most changes are proven by the deterministic checks that run at the end of every agent turn (whether the project still evaluates) and in the pipeline's lint (`nix flake check`); make those carry as much as they can first.
For the changes a user meets, name the user and the moment they meet the change; the check that proves it is the one that uses it the way that user would:

- A server or system configuration: build it and boot it in a throwaway virtual machine, then use the service it runs as a client would.
- A website: build it, serve it and use every changed page in a real browser at real screen sizes, with the keyboard and reduced motion.
- A client automation: run it against a sample run of its real inputs and compare what it produces with what the client expects.
- A library: use it from a small program that calls it the way its callers do.
- A root with state that callers reach in sequence or at once: drive it through many orders of its actions with a model run.

Start from the project's needs: `playbook.needs` in a NixOS or Home Manager configuration, `needs.nix` elsewhere.
Each names an experience someone outside the project relies on and the roots that serve it, so a change that touches those roots, or removes a workaround that `keeps` the need, is proven by driving that experience.
Where a change adds a root, `playbook-roots added` lists it and the pipeline's review asks about it; ask the person who relies on it and why, because only they know, and declare a need only where the reason is not obvious.
A need is not a test: drive it for the change and record the run, and delete the need once nobody relies on it.

Where the project declares the system it runs on, build a copy sized for the job from that declaration; do not mock the system.
Run these only when a change touches what the user meets, decided from the paths it changes, not on every change: a virtual machine or a browser costs minutes, and the end-of-turn evaluation check plus the pipeline's lint already cover the rest.
Prefer one check that drives the user's path over many agent-written tests that each prove a fragment.
The run of the scenario is the evidence: put what was driven and what it showed in the change, and do not freeze it into a test.
A test belongs only on a workaround, as its probe; everything else is shown by driving it.

## Build it like a compiler

The check evaluates the change against the whole project, not only the lines it touched.
It runs from a clean worktree with no approved `.envrc`, through a command the project documents.
When it fails, its output tells the agent what broke and where, so the follow-up is a fix, not a search.

Wire it in at the layer that fits:

- Fast and deterministic: in the flake's `checks`, so `nix flake check` runs it.
- Needs a browser, a virtual machine or a sample run: in the pipeline's test step, with instructions that say what to drive and to report what was driven live and what was only read.

Record what "done" means for this project in its `AGENTS.md`, in one sentence that the check enforces.

## Cut what it replaces

Delete the tests the new check makes redundant, those that assert what the user's path already proves, in the same change that adds it.
List each deleted test in the change with what now proves it, so the reviewer sees the trade and can keep one that guards an edge the user's path never reaches.

## Prove the check

Break the project on purpose in a way its user would notice, and confirm the check fails with a message that leads to the cause.
Restore it and confirm the check passes.
Report the check, the command that runs it, what it drives, and what it cannot see.

## References

Read [NixOS verification](./references/nixos.md) for merged-option evidence, closure audits, and VM labs.
Read [Nix packaging](./references/nix-packaging.md) to prove package builds and behavior before validating consumers.
Read [Model runs](./references/models.md) to drive a root with state through tear models without freezing their failures into tests.
