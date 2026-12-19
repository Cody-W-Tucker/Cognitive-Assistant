# Design a comparison

State the decision, arms, unit and primary outcome before reading outcomes.
Compare like with like: same tasks, model, settings and budget, changing one
thing. Randomize or pair assignments and reserve confirmatory cases. Set the
sample size, stopping rule and smallest worthwhile effect before starting.

Use replay when the same input can be rerun. Record the runner revision, replay
command, dataset, prompts and evaluator versions in Langfuse so others can rerun
and inspect outputs, scores and missing runs. Record package and skill versions,
injected context and tools.

Make version exposure visible: in a live study separate units by timestamp and
version metadata, excluding ambiguous exposure. For a noticed habit in live
work, use the `experiment` skill and its agreement, recording and judgment rules.
Report effects with uncertainty and eligible counts for each arm. For paired
replays, estimate differences by task rather than counting retries as new tasks.

## Iterative search on a replay dataset

When searching across multiple candidate prompt or skill edits before shipping,
use a frozen Langfuse replay dataset with four anti-noise guardrails:

1. **Freeze the split in Langfuse.** Create the replayable dataset using the
   `langfuse` skill, partitioned into a frozen `search` split and a sealed
   `held_out` split before editing. Never tune on `held_out`.
2. **Measure the baseline noise floor.** Score the unmodified baseline twice on
   `search` (`base` vs `base-repeat`) to measure run-to-run variance before
   promoting any edit.
3. **Search with hard gates and deterministic trajectory facts.** Propose
   candidate edits from `search` failure traces only. Enforce hard gates and
   deterministic trajectory facts (such as `claimed_done_after_error` or
   `announced_then_stopped`) before aggregate scores, set an explicit iteration
   and spend cap, and promote a candidate only if it passes every hard gate and
   its gain clears the `base` vs `base-repeat` noise floor.
4. **Confirm once on `held_out` and release by human review.** Score `base`
   against the final winner once on `held_out`, then hand the winning patch and
   `held_out` result to a human for release through the `prompts` repository
   workflow so Langfuse tracks the new version.
