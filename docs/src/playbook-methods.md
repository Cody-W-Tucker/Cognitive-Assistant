# Build and refine a playbook

Cognitive-Assistant holds the methods for creating and sharpening a project playbook, while the finished Kiwari product (templates, starter rules and checks) lives downstream in [kiwari](https://github.com/Cody-W-Tucker/kiwari).

```mermaid
flowchart LR
    person["You"] -->|"asks a method skill about a repository"| methods["Evaluate, extract, coherence or prune skill"]
    methods -->|"reads practices, checks and instructions"| target["Target repository"]
    methods -->|"returns findings or proposed rules"| person
    methods -->|"sends product changes to"| product["kiwari"]
```

| Part | How it's set up now | Lives in |
| --- | --- | --- |
| Evaluate skill | Reviews how a repository's practices, checks and agent instructions hold up against real work. | [SKILL.md](../../.agents/skills/playbook-evaluate/SKILL.md) |
| Extract skill | Turns recurring project lessons into deterministic lint rules or tool checks. | [SKILL.md](../../.agents/skills/playbook-extract/SKILL.md) |
| Coherence skill | Checks that rules, instructions and documentation agree without contradictions. | [SKILL.md](../../.agents/skills/playbook-coherence/SKILL.md) |
| Prune skill | Identifies stale prose, redundant rules and unnecessary complexity to remove. | [SKILL.md](../../.agents/skills/playbook-prune/SKILL.md) |
| Playbook method guidance | Records the boundary between method guidance here and the Kiwari product downstream. | [AGENTS.md](../../playbook/AGENTS.md) |

## Available playbook methods

Run these method skills against any target repository in your working directory:

| Method | What it does |
| --- | --- |
| **Evaluate** | Reviews how a repository's practices, checks and agent instructions hold up against real work. |
| **Extract** | Turns recurring project lessons into deterministic lint rules or tool checks. |
| **Coherence** | Checks that rules, instructions and documentation across a project agree without contradictions. |
| **Prune** | Identifies stale prose, redundant rules and unnecessary complexity to remove. |

## Separation from the playbook product

Changes to starter rules or templates belong in `kiwari`, not here. This repository consumes Kiwari as its `kiwari` input for development, forwarding only `packages.langfuse` and not re-exporting the Kiwari product. Delivery commands come from Kata (`kata submit`, `kata status`, `kata land`), not from a `project` package forwarded here.
