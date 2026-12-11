---
name: persona-workflow
description: Use when the person asks to build, resume, or replay their persona, or doctor reports a stage that is not complete; runs the `python -m core next` cards stage by stage.
---

## When to use a subagent

- The main agent talks to the person, appends interview entries, and runs deterministic CLI commands (`next`, `doctor`, `compile prepare`, `compile synthesize`, `doctor --stamp --write`). It never files evidence, drafts or grades a situation, or records a verdict itself.
- Every producing step (filing evidence, raising situations, drafting candidates) and every verifying step (compiling a compass, setting a situation aside, the viability verdict) is its own subagent, dispatched with the card's Prompt verbatim.
- The subagent that produced something never verifies it. Each evidence and situation-compass card carries a fresh `Author:` ID; never reuse a subagent session across cards, and give a verifier the record and the ledgers, not the producer's reasoning.

## Loop

1. Run `python -m core next`. When `Who` is `main agent`, do the card; when it names a subagent, dispatch that skill with the Prompt verbatim.
2. Interview turns overlap with filing. After the person answers, append the entry, run `next` (it offers the newest unfiled entry), dispatch the evidence card in the background, and run `python -m core next --stage interview` to ask the next question without waiting. Do not dispatch a second subagent for an entry whose subagent has not returned.
3. When an evidence subagent returns, read the situations it raised and its suggested questions; the next question card lists them with every open question.
4. Before dispatching compile or viability cards, wait for every running evidence subagent to return.
5. The persona is ready to compile when every questionnaire row is covered, every situation is settled or set aside by a verifier, and a current viability verdict says `viable`. `next` reaches compile only then.
6. Gate each stage with `python -m core doctor --stage <stage>` and repeat `next` until complete. Return IDs, paths, and gate results.
