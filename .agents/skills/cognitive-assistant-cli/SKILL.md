---
name: cognitive-assistant-cli
description: Use when running the Cognitive-Assistant doctor or situation ledger CLI and its harness workflow skills.
user-invocable: false
metadata:
  internal: true
---

## CLI

Use `python -m core doctor` (or `ca doctor`) to find the current workflow stage.
The main-agent orchestration, stage dispatch, and mandatory stage gates are
documented in `.agents/skills/persona-workflow/SKILL.md`.

The CLI deterministically manages evidence and situations, prepares compile
inputs, validates skills, and reports stage health. It does not interview,
interpret evidence, or generate persona artifacts itself. See
`docs/CLI-and-Command-Reference.md` for command details.
