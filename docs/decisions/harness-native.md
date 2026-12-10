# Run inside the harness

Decided 2026-12-09, following [STRATEGY.md](../../STRATEGY.md).

## Decision

Cognitive-Assistant runs inside an agent harness and does not become one.

- The in-repo improvement loop is removed: the Node runtime (`improve/`), its
  Python wrappers (`improve-*` commands), experience records, the living SOUL
  generations, outcome scoring, the lineage journal, and the Home Manager
  module that linked a living SOUL into Hermes and ran the pass on a timer.
- Context is gathered and presented by the harness agent through skills in the
  skill store, which name capabilities ("search the person's past sessions with
  whatever your harness provides"), never one harness's tools:
  - `workflow/persona-interview` is the first-persona path. It interviews the
    person and writes `workspaces/<profile>/artifacts/human_profile.md`
    directly; `questions.csv` is raw material for its question bank.
  - `workflow/situation-compass` reads a situation through the compass (one
    subagent per direction where the harness supports it) and records it.
- The repo keeps deterministic bookkeeping only: `core/situations.py` validates
  compass records, computes their evidence grade, appends them to the ledger
  under CA home, and writes the handoff prompt for whatever agent runs the loop
  downstream. It calls no model and reads no harness store.
- Persona prompts and questions ask for a positive decoding rubric (what the
  person means, where they work at their edge, when to act or stop), not for
  faults, blind spots or failure modes.

## Kept

- The bootstrap stages (`build-prompts`, `build-skills`, `build-tool-specs`,
  `build-translation-layer`, `build-alignment-spec`, `update`) still work from
  questionnaire answers or from interview-written profiles.
- `review-queue` stays: it feeds routing-mode labels, the input the strategy's
  mode classifier needs.

## Why

The improvement runtime carried more weight than it lifted, coupled the repo to
Langfuse and named harnesses (Hermes defaults, per-harness parsers), and
adopted SOUL changes on its own. The strategy puts the loop downstream and
keeps the repo closer to the person than to any harness.
