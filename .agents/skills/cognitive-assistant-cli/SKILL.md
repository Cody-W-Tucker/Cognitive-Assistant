---
name: cognitive-assistant-cli
description: Use when you need a Cognitive-Assistant command (`python -m core` or `ca`): doctor, next, evidence, situation, compile, blind, alignment-spec, or skill.
---

## Steps
Run `python -m core next` to get the next workflow card. Run the exact commands on the card, then repeat `next` until complete. During the interview, `python -m core next --wave` prints every card that can run in parallel now, ending with the main agent's question card, and `python -m core next --predict <root> ... --question "<question>"` prints one predictor card per situation the posed question tests; dispatch every subagent card from either at once.
