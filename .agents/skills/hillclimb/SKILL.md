---
name: hillclimb
description: Use when optimizing a prompt, skill, or harness instruction offline against a frozen Langfuse replay dataset with held-out validation, a noise-floor check, hard trajectory gates, and human patch release before shipping.
---

# Hillclimb

Run an offline counterfactual proving-ground loop when a prompt, skill, or instruction change can be replayed against a frozen Langfuse dataset before shipping.

## When to use `hillclimb` vs `experiment`

| Tool | Role | When to use |
| --- | --- | --- |
| `hillclimb` | Offline counterfactual proving ground | You have replayable cases in Langfuse and want to search over candidate prompt or skill patches under a frozen split, noise floor, trajectory gates, and budget cap. |
| `experiment` | Live observational before/after in Langfuse | The behavior depends on real day-to-day sessions and must be measured after shipping. |

Langfuse is the single system of record for traces, datasets, prompt versions, and post-release measurement.

Use the `langfuse` skill for all Langfuse mechanics: trace access, dataset creation (its `references/create-dataset.md`), dataset runs and experiments, and score reads (via `@langfuse/cli` as that skill directs). This skill owns only the search discipline below; do not improvise a dataset or run mechanism outside that route.

## Anti-noise guardrails

1. **Freeze the `search`/`held_out` split from Langfuse.** Using the `langfuse` skill, build the replay dataset from Langfuse traces and freeze the partition between `search` cases and `held_out` cases before editing any prompt or skill. Never tune on `held_out`.
2. **Read the noise floor first (`base` vs `base-repeat`).** Run the unmodified baseline as two dataset runs on the `search` split through the `langfuse` skill, named `base` and `base-repeat`, and compare their scores. Treat run-to-run variance as the noise floor and reject candidate gains that do not clear it.
3. **Enforce hard gates and deterministic trajectory facts.** Check deterministic trajectory facts (tool calls, invariants, constraints, safety checks, or code checks) as hard gates first. Reject any candidate that regresses a hard gate regardless of aggregate score.
4. **Run a single `held_out` check and release by human review.** Cap iterations and spend before searching. Once a candidate wins on `search`, run it once as a dataset run on the `held_out` split through the `langfuse` skill, present the diff and `held_out` result for human review, and release approved changes through the normal `prompts` repository workflow so Langfuse tracks the new version.
