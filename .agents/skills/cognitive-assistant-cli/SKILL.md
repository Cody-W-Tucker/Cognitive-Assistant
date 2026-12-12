---
name: cognitive-assistant-cli
description: Use when you need a Cognitive-Assistant command (`python -m core` or `ca`): doctor, next, evidence, situation, compile, blind, alignment-spec, or skill.
---

## Steps
Run `python -m core next` for the current card. Follow its commands and return to `next` until complete or paused for human review. `next --wave` prints parallel discovery work or the next gated step. `next --predict <root> ... --question "<question>"` prints a predictor card per situation. Dispatch parallel cards together. Pass each subagent only its Dispatch line; `python -m core card <id>` prints the instructions and marks it claimed. Wait for running work before checking readiness. `python -m core interview suggest` records an evidence worker's suggestion.
