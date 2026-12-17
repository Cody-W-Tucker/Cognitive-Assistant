# Cognitive-Assistant Strategy

## Vision

<!-- vision: author-approved 2026-12-17 -->

`Cognitive-Assistant` exists so that anyone working with agents gets better results over time without having to become an applied researcher or repeat tedious trial and error.
It gives capable models the toolkit to introspect, evaluate, and self-improve against live work, turning evidence into compounding capability.
It owns exactly one thing: the applied research toolkit and integration layer that lets downstream projects test, measure, and adopt improvements in real time.

### Rigor runs alongside productivity

Work starts whenever someone points at a new capability to implement, a promising idea, or live friction that needs fixing.
Instead of pausing productivity for research, the downstream project implements the candidate intervention in real time while `Cognitive-Assistant` builds what will validate or invalidate it.
The system runs on demand as a support mechanism, never as a gatekeeper: when asked whether a change has settled, it reports honestly and leaves the shipping decision to the person.
The underlying question is what actually improves how a person and agents work together over time, and which interventions earn their keep versus add noise as models and tasks change.
Anyone using this library can arrive at different rules, tools, and setups than its author because the method follows their evidence rather than baking in one person's preferences.

### Evidence shapes the lightest mechanism

When imported into a new or already established system, this library extracts what matters, measures it against real outcomes or validated detectors, and routes each finding to the lightest mechanism that holds it.
A prose preference that belongs in automation becomes a deterministic check or lint rule so the agent does not have to remember it, while other findings become targeted prompts, personas, reusable skills, language templates, verification pipelines, or dedicated specialist agents with their own tools and approval boundaries.
Removing a capability that fails to beat a simpler baseline is a first-class result, and an inconclusive study is reported as inconclusive rather than forced into a win.
The agent that does the work never grades or approves it, evaluation runs in a separate session against evidence the worker did not write, unknown outcomes stay unscored, and semantic scoring requires calibration before it counts.

### Scope

`Cognitive-Assistant` is a public, stateless library holding the methods, CLI tools, minimal skills, schemas, domain-specific scorers, and harness-agnostic evaluation glue for running applied research from any downstream project.
Each study ends in concrete placement: project-specific fixes stay in the downstream project, reusable products and templates live in their own downstream repositories, and general method or tooling gaps signal back here as issues rather than automated pull requests.
Langfuse is the native system of record for operational data, traces, prompt versions, and scores, while downstream projects remain free to bring other trace or evaluation sources when needed.
Anonymized case studies and settled lessons remain visible and inspectable alongside the library, separate from personal or client state.
The repo holds itself to its own standard by testing its methods against live work, distilling useful strategy prose into real mechanisms, and retiring unused machinery cleanly.

A change aligns when it sharpens how an idea or intervention is built, measured, or independently reviewed, when it adds reusable scorers, schemas, or harness-agnostic tooling for downstream projects, or when it removes unmeasured complexity or duplicate machinery.
A change should be resisted when it commits personal or client state, ships a generated product or reusable domain template here, lets the worker evaluate its own work, forces unsolicited runs or automated pull requests, or adds an uncalibrated score.

## System map

<!-- system map: author-approved 2026-12-16 -->

`Cognitive-Assistant` holds the methods and operations for creating, evaluating and improving how agents work.
It teaches an agent how to produce and improve personas, playbooks and agent behavior; it does not own the generated products or a particular harness.
Those live downstream: the playbook product in `dev-templates`, a person's harness configuration in their system configuration, and finished persona artifacts in their public-by-choice prompts repository.
The methodology must be able to produce results substantially different from its author's preferences.

### Components

Each component lives in its own folder, with its own strategy, which governs work inside that folder.
Where a component strategy says "this repo", it means its component.
Where a component strategy and this map disagree, this map wins.

- `persona/`: the personal layer, the translation between one person and the model they work with, run as an interview. Its strategy is `persona/STRATEGY.md`; its code lives there as `persona/core/`, `persona/profiles/`, `persona/worker-prompts/` and `persona/driver/`.
- `playbook/`: methods and skills for creating and improving a playbook: how to extract engineering lessons, create deterministic checks and verification, evaluate practices and design language templates. The actual playbook, starter rules, checks, language templates, verification pipelines and skills for working in a project live in `dev-templates`.
- `langfuse/`: the one Langfuse client. It pushes the prompts and skills the components ship as new prompt versions, labelled with the commit, runs detectors over traces as scores, and holds the datasets and experiments that compare versions. It holds evaluation methods, never prompt text.
- `harness/`: minimal reusable integration glue for an existing harness, such as context composition and evaluation hooks. A person's harness configuration, provider and model choices, skills and wiring live in their system configuration.

### Downstream products

- `dev-templates`: the playbook product anyone can adopt without knowing Cognitive-Assistant exists. Cognitive-Assistant consumes it as its own `playbook` flake input for development: it forwards only `packages.langfuse` and `packages.project`, the narrow integration packages its prompts dev shell needs, and provides `packages.turn-check` for its own use. The rest of the product stays downstream, and projects take the playbook directly from `dev-templates`.
- The system configuration (NixOS): the person's enabled harnesses, settings, hooks, installed skills and service wiring.
- The public prompts repository (public by choice, so it holds no names or private details): a person's finished `SOUL.md`, specialist bot profiles under `bots/<name>/`, skills and experiment records.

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
What it produces for a person lives in their own public prompts repository, which takes this one as a flake input: finished SOUL, skills and experiment records.
Interview notes, ledgers and everything built on the way to a finished artifact are runtime state in `$CA_HOME`, outside every repository.
Traces, memory and session history live in their services.

### Separation that stays

The agent that does the work never grades or approves it; evaluation runs in another session, against evidence the worker did not write.
The persona does not depend on the playbook, and a company adopting the playbook does not take on anyone's persona.
There is one flake at the root; components are folders, not flakes, and products are separate repositories rather than exports here.
Cognitive-Assistant consumes `dev-templates` as its playbook input for its own development. It forwards `packages.langfuse` and `packages.project` for its prompts dev shell and provides `packages.turn-check` for its own use; it does not re-export the playbook's templates, skills, harness modules, checks or dev shell.

### Order of work

Each step is its own change, and each starts with every check passing.

1. This map, with the persona strategy moved to its folder.
2. `dev-templates` is restored as an independent product repository; this repository consumes it as the `playbook` input for its own development, forwarding only the narrow integration packages its prompts dev shell needs and keeping the rest of the product downstream.
3. The Langfuse client: prompt push and version tags on traces. What it replaces is deleted.
4. Duplicates are removed one at a time, each compared against a Langfuse baseline taken before the cut.
5. The persona workflow becomes the interview, and its code moves into `persona/`.
6. Personal harness configuration moves to the system configuration; only minimal integration glue stays here.

A change aligns when it teaches an agent how to create, evaluate or improve something, removes a second implementation of a job, moves evidence into Langfuse, or lets a change to what an agent receives be measured after it ships.
A change should be resisted when it adds a generated product or a broad product re-export here, adds a session reader, version store or evaluation store outside Langfuse, commits personal data, splits a component into its own flake or repository, or lets the agent that did the work evaluate it.
