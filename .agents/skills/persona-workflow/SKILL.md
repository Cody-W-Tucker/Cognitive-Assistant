---
name: persona-workflow
description: Orchestrate the gated persona learning workflow.
---

## When To Use
Use when orchestrating the gated persona learning workflow.

## Steps
Run `python -m core next`. When `Who` is `main agent`, do the card; when it names a subagent, dispatch that skill and pass the card `Prompt` verbatim. Gate with `python -m core doctor --stage <stage>`, then repeat `next` until complete. Return IDs, paths, and gate results.
