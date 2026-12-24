# Build and refine a playbook

Cognitive-Assistant holds the methods for creating and sharpening a project playbook, while the finished playbook product (templates, starter rules, checks and shipping tools) lives downstream in [dev-templates](https://github.com/Cody-W-Tucker/dev-templates).

## Available playbook methods

Run these method skills against any target repository in your working directory:

| Method | What it does |
| --- | --- |
| **Evaluate** | Reviews how a repository's practices, checks and agent instructions hold up against real work. |
| **Extract** | Turns recurring project lessons into deterministic lint rules or tool checks instead of prose. |
| **Coherence** | Checks that rules, instructions and documentation across a project agree without contradictions. |
| **Prune** | Identifies stale prose, redundant rules and unnecessary complexity to remove. |

## Separation from the playbook product

Changes to starter rules, templates or shipping tools belong in `dev-templates`, not here. This repository consumes `dev-templates` as its own `playbook` input for development and does not re-export the playbook product.

## How it's built

- [Playbook method guidance](../../playbook/AGENTS.md)
- [Evaluate skill](../../.agents/skills/playbook-evaluate/SKILL.md)
- [Extract skill](../../.agents/skills/playbook-extract/SKILL.md)
- [Coherence skill](../../.agents/skills/playbook-coherence/SKILL.md)
- [Prune skill](../../.agents/skills/playbook-prune/SKILL.md)
