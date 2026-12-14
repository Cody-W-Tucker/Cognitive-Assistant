---
name: cognitive-assistant-cli
description: "Use when you need a Cognitive-Assistant command (`python -m core` or `ca`): doctor, card, evidence, situation, compile, blind, alignment-spec, or skill."
---

## Steps
For the main-agent workflow use `persona-workflow` and `ca-workflow plan`. The driver emits worker tasks to dispatch; `python -m core card <id>` prints a worker's instructions and marks it claimed. `python -m core interview suggest` records an evidence worker's suggestion. Use `doctor` for process-gate inspection.
