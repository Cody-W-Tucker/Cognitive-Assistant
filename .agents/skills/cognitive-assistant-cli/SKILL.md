---
name: cognitive-assistant-cli
description: Use when you need a Cognitive-Assistant command (`python -m core` or `ca`): doctor, next, evidence, situation, compile, blind, alignment-spec, or skill.
---

## Steps
Run `python -m core next` to get the next workflow card. Run the exact commands on the card, then repeat `next` until complete. During the interview, `python -m core next --wave` prints every card that can run in parallel now, ending with the main agent's question card, and `python -m core next --predict <root> ... --question "<question>"` prints one predictor card per situation the posed question tests; dispatch every subagent card from either at once. A subagent card prints only its ID and a Dispatch line: pass that line to the named skill and nothing else, and the subagent reads its full instructions with `python -m core card <id>`, which marks the card claimed so later waves list it as running. Subagents return one line; their results reach the main agent on the next card. `python -m core interview suggest` records the open situation an evidence subagent thinks should be asked next.
