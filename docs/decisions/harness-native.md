# Run inside the harness

Decided 2026-12-09, following [STRATEGY.md](../../STRATEGY.md).

## Decision

Cognitive-Assistant runs inside an agent harness and does not become one.
Harness skills gather and compile context; repository scripts provide only
deterministic ledger and diagnostic support.

- `persona-interview` creates profile evidence.
- `situation-compass` gathers compass evidence and records it in the ledger.
- `persona-compile` compiles profile evidence and eligible ledger records into
  persona artifacts.
- `doctor` reports missing or stale inputs and suggests the next skill.

The situation ledger is append-only under CA home. Handoff excludes records
below grade 2. The downstream learning loop remains outside this repository.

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
