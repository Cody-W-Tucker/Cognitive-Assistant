---
name: cognitive-assistant-cli
description: Use when running the Cognitive-Assistant doctor or situation ledger CLI and its harness workflow skills.
user-invocable: false
metadata:
  internal: true
---

## CLI

Run `python -m core doctor [--profile existential|operational] [--json|--stamp]`
to inspect inputs, skills, ledger and compiled artifact freshness. `--stamp`
prints the canonical compile stamp.

Situation commands are `python -m core situation template|add|list|show|handoff`.
Use `python -m core situation --help` or the
`docs/CLI-and-Command-Reference.md` page for flags. `python -m core list-profiles`
prints registered profiles.

## Harness workflow

Load skills from `workspaces/skills/`. Use `persona-interview` to build profile
evidence, `situation-compass` to collect and record evidence, and
`persona-compile` to create or replay persona artifacts. Run doctor first; it
suggests the next skill when an input or output is missing or stale.
