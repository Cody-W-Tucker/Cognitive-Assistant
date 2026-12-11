---
name: persona-workflow
description: Use when the person asks to build, resume, or replay their persona, or doctor reports a stage that is not complete; runs the `python -m core next` cards stage by stage.
---

## When to use a subagent

- The main agent talks to the person, composes and poses each question, appends interview entries, decides when to call the viability check, and runs deterministic CLI commands (`next`, `doctor`, `blind start`, `compile prepare`, `compile synthesize`, `doctor --stamp --write`).
- Every producing step (seeding situations, filing and extending evidence, raising situations, predicting an answer, drafting candidates) and every verifying step (comparing predictions with an answer, compiling a compass, setting a situation aside, the viability verdict) is its own subagent, dispatched with the card's Prompt verbatim.
- The subagent that produced something never verifies it. Each evidence, situation-compass, and situation-predict card carries a fresh `Author:` ID; never reuse a subagent session across cards, and give a verifier the records and ledgers, not the producer's reasoning.

## Loop

1. Run `python -m core next` (add `--profile P` to work one profile's gates). When `Who` is `main agent`, do the card; when it names a subagent, dispatch that skill with the Prompt verbatim.
2. One interview feeds every profile; its notes, evidence, comparison, and pose cards are shared. Each turn: pick two to four open situations across profiles that one concrete question can test, run `next --predict <root> <root> ... --question "<the question>"`, dispatch every predictor card at once in the background, and pose the question. Append the answer under a heading naming every root it tested, run `next --wave`, dispatch every subagent card it prints at once in the background (filing, one comparison per answered entry, compass compiles, seeds), and pose the next question from the card it ends with. Do not dispatch a second subagent for an entry, prediction, or situation whose subagent has not returned.
3. When an evidence subagent returns, read the situations it updated or raised and its suggested next hypothetical. When a comparison subagent returns, read each verdict and learning; one answer can settle several situations at once. Pass those learnings into the next question you compose.
4. Before dispatching compile or viability cards, wait for running evidence subagents to return.
5. A situation is settled when its compass is compiled at grade 2 or higher and its latest prediction of its current hypothetical matched. Viability, compile, the blind test, and skills stay per profile. When you judge agents could predict the person across a profile's situations, run `next --profile P --viability` and dispatch the verifier; `not_yet` gaps become your next hypotheticals. `next` reaches compile only after a current `viable` verdict.
6. After compile, the validate stage runs the blind test: `blind start`, held-out hypotheticals from a case writer, blind predictions from the compiled outputs and from a control, the held-out questions posed to the person (answers go only to the blind test notes), and a blind judge. It passes when every case matches and the outputs beat the control; misses go back into the interview or a fresh compile.
7. Gate each stage with `python -m core doctor --stage <stage>` and repeat `next` until complete. Return IDs, paths, and gate results.
