---
name: persona-workflow
description: Use when the person asks to build, resume, or replay their persona, or doctor reports a stage that is not complete; runs the `python -m core next` cards stage by stage.
---

## When to use a subagent

- The main agent talks to the person, composes and poses each question, records interview entries with `interview add` and `interview follow-up`, decides when to call the viability check, and runs deterministic CLI commands (`next`, `doctor`, `blind start`, `compile prepare`, `compile synthesize`, `doctor --stamp --write`).
- Every producing step (seeding situations, filing and extending evidence, raising situations, predicting an answer, drafting candidates) and every verifying step (comparing predictions with an answer, compiling a compass, setting a situation aside, the viability verdict) is its own subagent, dispatched with the card's Dispatch line and nothing else.
- The subagent that produced something never verifies it. Each evidence, situation-compass, situation-predict, and blind-test card carries its own `Author:` ID; never reuse a subagent session across cards, and give a verifier the records and ledgers, not the producer's reasoning.

## Keep the main agent's context small

The main agent's context is the expensive one. A subagent card prints only its ID and a Dispatch line; the subagent reads its full prompt with `python -m core card <id>`, which marks the card claimed. Subagents write everything they produce to the ledgers and return one line. What the main agent needs from that work (learnings, changed situations, suggested next questions, viability gaps, and suggested next moves) reaches it on the next question card, so do not ask a subagent for more, and do not read ledgers the card already summarizes.

## Loop

1. Run `python -m core next` (add `--profile P` to work one profile's gates). When `Who` is `main agent`, do the card; when it names a subagent, pass its Dispatch line to that skill.
2. One interview feeds every profile; its notes, evidence, comparison, and pose cards are shared. Each turn: pick two to four open situations across profiles that one concrete question can test, run `next --predict <root> <root> ... --question "<the question>"`, dispatch every predictor card at once in the background, and pose the question. Record the answer with `interview add --root <root> ...`, which appends it under a heading naming every root it tested, run `next --wave`, dispatch every subagent card it prints that is not already running, at once in the background (filing, one comparison per answered entry, compass compiles, seeds), and pose the next question from the card it ends with. A card marked claimed has a subagent running; dispatch it again only if that subagent returned without finishing.
3. A situation is open when it is `hypothetical`; the question card ranks open situations, leaves off any whose current hypothetical missed twice (its compile card rewrites or sets it aside), and lists suggested next moves: when to run viability, when to stop asking a situation, and when to change direction because recent questions settled nothing or every open situation still needs evidence. The suggestions advise; the main agent decides.
4. Before dispatching compile or viability cards, wait for running evidence subagents to return.
5. A situation is settled when its compass is compiled at grade 2 or higher and its latest prediction of its current hypothetical matched. Viability, compile, the blind test, and skills stay per profile. When you judge agents could predict the person across a profile's situations, or the question card suggests it, run `next --profile P --viability` and dispatch the verifier; `not_yet` gaps come back on the question card as your next hypotheticals. `next` reaches compile only after a current `viable` verdict.
6. After compile, the validate stage runs the blind test: `blind start`, held-out hypotheticals from a case writer, blind predictions from the compiled outputs and from a control, the held-out questions posed to the person (answers go only to the blind test notes), and a blind judge. It passes when every case matches and the outputs beat the control; misses go back into the interview or a fresh compile.
7. Gate each stage with `python -m core doctor --stage <stage>` and repeat `next` until complete. Return IDs, paths, and gate results.
