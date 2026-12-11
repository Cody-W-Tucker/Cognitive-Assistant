---
name: situation-predict
description: Use when a `next` card asks you to predict how the person would answer a hypothetical situation.
---

## Steps
The card Prompt is your instruction and its `Author:` ID goes on the prediction you add. The person is answering while you work; never read their new answer. The posed question may test several situations at once, each with its own predictor running in parallel; predict only what your situation's hypothetical asks, as the person would answer it inside the posed question. Predict the direction of their answer from the situation's compass, the evidence and situation ledgers, earlier learnings, and any tool or source available to you, then record it with `python -m core prediction add`. Return the prediction ID and the prediction.
