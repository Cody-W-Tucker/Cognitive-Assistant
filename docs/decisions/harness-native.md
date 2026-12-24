# Run inside the harness

Decided 2026-12-09 (originally under the retired persona strategy; now governed by [STRATEGY.md](../../../STRATEGY.md)).

## Decision

Cognitive-Assistant runs inside an agent harness and does not become one.
Harness skills gather and compile context; repository scripts provide only
deterministic ledger and diagnostic support.

- `persona-interview` creates profile evidence.
- `situation-compass` gathers compass evidence and records it in the ledger.
- `persona-compile` compiles profile evidence and eligible ledger records into
  persona artifacts.
- `doctor` reports missing or stale inputs and suggests the next skill.

The situation ledger is append-only under CA home. The harness dispatches a
compass compiler to assess semantic direction fit and assign the grade;
handoff excludes records below grade 2. The downstream learning loop remains
outside this repository.

## Why

The repository should serve the inside-the-harness approach without carrying
machinery that does not support it. The person put it this way:

> "We want the only scripts now to serve the new inside of harness approach.
> The cli should handle the ledger, evidence grade/storage and a doctor script
> to show what's missing to guide the agent inside the harness"

## 2026-12-09 follow-up

The model-calling bootstrap stages, review-queue, corpus ingestion and
extractor, QMD integration, and `profiles/` inputs were removed. The three
workflow skills now replace those stages: persona-interview creates profile
inputs, persona-compile creates artifacts, and doctor guides the agent through
missing or stale work. This keeps the CLI focused on ledger storage, evidence
grading and diagnostics, while model-dependent work stays with the harness.

## 2026-12-10 review follow-up

Evidence is the atomic layer under situations; a situation is a compass cluster
of evidence IDs. The doctor gates process stages rather than mandating a fixed
shape for final outputs. Stage subagents do bounded work, while the main agent
owns the gates between stages.

Ensemble drafting and synthesis remain in the compile process. The CLI prepares
the draft and synthesis prompts deterministically; models do the drafting and
synthesis in the harness. The CLI also renders the alignment spec, and skill
enhancement remains part of the delivered system. Skills may use
`invocation: human` when explicit invocation is appropriate.

The `profiles/` directory is restored as committed process material. Its
questionnaires are restored as designed: shadow integration and failure modes
are the edge the project pushes; the agent finds the positive when writing the
profile rather than asking the person to invert real life into a positive.

## 2026-12-15 follow-up

The stage skills were removed. A worker's card already carried its complete
instructions, and the skills repeated them in shorter words that drifted: the
evidence card forbade reading blind-test notes and its skill did not say so.
`persona-interview` is the only loop skill, the driver names a `role` instead of
a skill, and a worker rule has one home, its card prompt.

The legacy driver and its card prompts were later removed; persona workers now
receive self-contained card prompts issued through `persona_worker` in the
shared interview loop.
