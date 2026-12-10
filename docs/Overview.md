# Overview

The Cognitive Assistant (CA) is a persona-level translation layer between a
person and whatever model they work with; [STRATEGY.md](../STRATEGY.md) states
what it is for and how to judge a change against it.

CA runs inside an agent harness. The harness agent gathers and presents
context through two skills: `persona-interview` writes each profile's
`human_profile.md`, and `situation-compass` records compass-graded situations in
the ledger under CA home, which `situation handoff` turns into a prompt for the
agent that runs the learning loop downstream. The bootstrap pipeline below
turns the profiles into the SOUL, posture, skills, tool specs and alignment
spec.

## Pipeline

```text
persona-interview skill (in the harness)   or   profiles/<name>/questions.csv
        |                                            |  ask-questions, build-prompts
        v                                            v
workspaces/<name>/artifacts/human_profile.md
        |  build-skills       -> workspaces/skills/<name>/<slug>/SKILL.md
        |  build-tool-specs   -> workspaces/operational/artifacts/tool_specs/*.md
        v
both human profiles
        |  build-translation-layer
        v
workspaces/alignment/artifacts/{INTERACTION_POSTURE.md, SOUL.md}
all skills
        |  build-alignment-spec
        v
workspaces/alignment/artifacts/alignment_spec.md

```

The operational profile can also normalize raw exports first with
`ingest-corpus` (see [Layer Profiles](Layer-Profiles.md)). `update` runs
`build-prompts`, `build-skills`, `build-tool-specs`, then the two cross-profile
stages; it does not re-run `ask-questions` or `ingest-corpus`.

## Repository layout

```text
core/                 the Python pipeline and CLI (python -m core)
  config.py           LayerProfile declarations (one per profile)
  paths.py            repo paths for skills/alignment and CA home locations
  llm.py              model calls for the bootstrap stages
  langfuse_review.py  Langfuse review queue refill (review-queue)
profiles/<name>/      profile inputs: questions.csv, prompts/
profiles/alignment/   prompts for the translation layer and alignment spec
workspaces/<name>/    profile data/ (gitignored) and artifacts/
workspaces/skills/    the skill store
workspaces/alignment/ bootstrap SOUL, posture, alignment spec
checks/               Playbook rules, rule fixtures, and encoding check
flake.nix             packages, modules, dev shell, and verification checks
```

## Glossary

- **Layer profile**: a `LayerProfile` in `core/config.py` (`existential` or
  `operational`) that declares a layer's prompts, QMD collections, skills and
  tool specs.
- **QMD**: local markdown search CLI; `ask-questions` retrieves evidence from
  it and refuses to answer when retrieval is missing, empty or stale.
- **Human profile**: `workspaces/<name>/artifacts/human_profile.md`, the
  synthesized description of the person for one layer.
- **Bootstrap SOUL**: `workspaces/alignment/artifacts/SOUL.md`, built by
  `build-translation-layer`.
- **Alignment spec**: a personalized artifact verification checklist at
  `workspaces/alignment/artifacts/alignment_spec.md`.
