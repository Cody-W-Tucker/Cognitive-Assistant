---
name: persona-workflow
description: Use when the person asks to build, resume, or replay their persona, or doctor reports a stage that is not complete; runs the `python -m core next` cards stage by stage.
---

## Steps
Run `python -m core next`. When `Who` is `main agent`, do the card; when it names a subagent, dispatch that skill and pass the card `Prompt` verbatim. Gate with `python -m core doctor --stage <stage>`, then repeat `next` until complete. Return IDs, paths, and gate results.
