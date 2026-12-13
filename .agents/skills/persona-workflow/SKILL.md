---
name: persona-workflow
description: Use when the person asks to build, resume, or replay their persona, or doctor reports a stage that is not complete; runs the `python -m core next` cards stage by stage.
---

## When to use a subagent

- The main agent talks to the person, composes and poses each question, records interview entries with `interview add` and `interview follow-up`, and runs deterministic CLI commands (`next`, `doctor`, `blind start`, `compile prepare`, `compile synthesize`, `doctor --stamp --write`).
- Every producing step (seeding situations, filing and extending evidence, raising situations, predicting an answer, drafting candidates) and every verifying step (comparing predictions with an answer, compiling a compass, setting a situation aside, the viability verdict) is its own subagent, dispatched with the card's Dispatch line and nothing else.
- The subagent that produced something never verifies it. Each evidence, situation-compass, situation-predict, and blind-test card carries its own `Author:` ID; never reuse a subagent session across cards, and give a verifier the records and ledgers, not the producer's reasoning.

## Keep the main agent's context small

The main agent's context is the expensive one. A subagent card prints only its ID and a Dispatch line; the subagent reads its full prompt with `python -m core card <id>`, which marks the card claimed. Subagents write everything they produce to the ledgers and return one line. What the main agent needs from that work (learnings, changed situations, suggested next questions, viability gaps, and suggested next moves) reaches it on the next question card, so do not ask a subagent for more, and do not read ledgers the card already summarizes.

## Loop

1. Run `python -m core next` (add `--profile P` to work one profile's gates). When `Who` is `main agent`, do the card; when it names a subagent, pass its Dispatch line to that skill.
2. Ask only on a question card. The shared interview can test several roots with one question. Dispatch `next --predict <root> ... --question "<the question>"` cards together before recording the answer. After `interview add`, run `next --wave`. Dispatch parallel work together and wait for it before calling `next` again. Redispatch a claimed card only if its worker returned without finishing, or `next` reprints its Dispatch line as a stale claim (see the CLI reference `next` section).
3. `next` calls for independent readiness review. A current `viable` means enough information for a first draft. Follow a `not_yet` card for one blocking question. Stop on a human review card and discuss its reason; do not retry it automatically.
4. Compile both profiles. Replay known situations using independent predictors and a blind judge before spending the person's time on held-out questions. Keep held-out answers in the blind notes. If a prediction misses, dispatch the separate diagnosis card; follow `next` to recompile, resolve one knowledge gap, or pause. For recompile, dispatch a fresh independent blind-test agent to submit one atomic adjustment batch covering each miss once. Active generalized rules carry through draft and synthesis, without raw test text; changing them invalidates compile. Before `blind start`, dispatch an independent blind-test agent to review target excerpts against the current adjustment fingerprint and artifact digest, or pause for human review on a problem. Replay tests regression; adjusted profiles use fresh held-out cases rather than the bank to test transfer. A tie calls for a more discriminating case.
5. Gate each stage with `python -m core doctor --stage <stage>`. Completion requires every case to match and the outputs to beat the control for each profile. Return IDs, paths, and gate results.
