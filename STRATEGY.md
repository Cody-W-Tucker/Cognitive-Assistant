# Cognitive-Assistant Strategy

## System map

<!-- system map: author-approved 2026-12-14 -->

`Cognitive-Assistant` is the one place everything that shapes how agents work is built, shipped and evaluated.
It holds two layers: the persona, which is personal to one person, and the playbook, which a company runs across all its projects.
Evaluation of both runs through Langfuse, so every change to what an agent receives can be traced to how agents behaved afterwards.
It exists because keeping these as separate repositories cost more in keeping them in step than the separation was worth.

### Components

Each component lives in its own folder, with its own strategy, which governs work inside that folder.
Where a component strategy says "this repo", it means its component.
Where a component strategy and this map disagree, this map wins.

- `persona/`: the personal layer, the translation between one person and the model they work with, run as an interview. Its strategy is `persona/STRATEGY.md`; its code lives there as `persona/core/`, `persona/profiles/`, `persona/worker-prompts/` and `persona/driver/`.
- `playbook/`: deterministic checks, the dev-shell templates and the flakes projects consume, and Extract, which turns prose rules into checks. Its strategy is `playbook/STRATEGY.md`.
- `langfuse/`: the one Langfuse client. It pushes the prompts and skills the components ship as new prompt versions, labelled with the commit, runs detectors over traces as scores, and holds the datasets and experiments that compare versions. It holds evaluation methods, never prompt text.
- `harness/`: the configuration of every agent harness: skills, hooks, memory and session search. A system configuration only enables the harnesses; all customization lives here, where it can be evaluated.

### One system of record

Langfuse holds every trace, prompt version and score.
No component builds its own session reader, version history, diff of what an agent receives, or store of evaluation results.
A prompt reaches Langfuse when a change merges to the default branch, labelled `production` with its commit; a local push for experiments is labelled `dev`.
Every trace carries the versions of what the agent received, so a change's effect on cost, speed and corrections shows after it ships.

### Each job is built once

The reason behind an instruction is recorded once, in one record shape, and anything else that needs it points at that record.
Gates, doctors, skill distribution and checks for stale or redundant instructions each have one implementation, shared by both layers.
A duplicate found in a component is removed, not reconciled.

### The library holds no state

This repository is a public, stateless library: it holds the functionality and nothing about the person using it.
What it produces for a person lives in their own private prompts repository, which takes this one as a flake input: finished SOUL, skills and experiment records.
Interview notes, ledgers and everything built on the way to a finished artifact are runtime state in `$CA_HOME`, outside every repository.
Traces, memory and session history live in their services.

### Separation that stays

The agent that does the work never grades or approves it; evaluation runs in another session, against evidence the worker did not write.
The persona does not depend on the playbook, and a company adopting the playbook does not take on anyone's persona.
There is one flake at the root; components are folders, not flakes.

### Order of work

Each step is its own change, and each starts with every check passing.

1. This map, with the persona strategy moved to its folder.
2. `dev-templates` moves into `playbook/` with its history, unchanged; then every flake that takes it as an input is pointed here directly, and `dev-templates` is archived.
3. The Langfuse client: prompt push and version tags on traces. What it replaces is deleted.
4. Duplicates are removed one at a time, each compared against a Langfuse baseline taken before the cut.
5. The persona workflow becomes the interview, and its code moves into `persona/`.
6. Harness configuration moves in from the system configuration.

A change aligns when it removes a second implementation of a job, moves evidence into Langfuse, or lets a change to what an agent receives be measured after it ships.
A change should be resisted when it adds a session reader, version store or evaluation store outside Langfuse, commits personal data, splits a component into its own flake or repository, or lets the agent that did the work evaluate it.
