---
name: cognitive-assistant-cli
description: Use when running the Cognitive-Assistant doctor or situation ledger CLI and its harness workflow skills.
user-invocable: false
metadata:
  internal: true
---

## CLI

Run `python -m core doctor` (or `ca doctor`) to find the current workflow stage,
then follow `.agents/skills/persona-workflow/SKILL.md`, which dispatches each
stage and gates it with `python -m core doctor --stage <stage>`.

The CLI manages the evidence and situation ledgers, prepares and synthesizes
compile runs, renders the alignment spec, reviews and diffs skills, and reports
stage health. `docs/CLI-and-Command-Reference.md` lists every command.
