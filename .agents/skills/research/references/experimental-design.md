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
   promoting any edit. Compare per task, not in aggregate. First reduce each
   task in each arm to one score, the mean of its scores in that arm, so
   retries count as the same task. A paired difference uses only tasks scored
   in both arms being compared; report how many tasks each pairing excludes
   for a missing arm, and apply this same reduction and pairing rule to every
   comparison below. Call a comparison paired-complete when every task in
   its split is scored in both arms. Establish the noise floor, the mean
   absolute per-task paired difference `base-repeat` minus `base` over every
   task in `search`, only from a paired-complete `base`/`base-repeat`
   comparison; if that comparison is not paired-complete, including when it
   pairs on no task, no floor is established — rerun it to completion or stop
   the search. A gain from a
   comparison that is not paired-complete never promotes or confirms a
   candidate, however large it is on the paired subset.
3. **Search with hard gates and deterministic trajectory facts.** Propose
   candidate edits from `search` failure traces only. Enforce, before
   aggregate scores, only hard gates that are deterministic trajectory facts
   defined and validated for this dataset before the search begins (see
   [Define a detector](detector-design.md) and
   [validate it](evaluator-validation.md)); reject any candidate that fails
   one, set an explicit iteration and spend cap, and promote a candidate only
   if it passes every hard gate and its mean per-task paired gain over `base`
   on `search`, from a paired-complete comparison, exceeds the noise floor.
4. **Confirm once on `held_out` and release by human review.** Score `base`
   against the final winner once on `held_out`. Confirm the winner only if it
   passes every hard gate on `held_out` and its mean per-task paired gain over
   `base` there, from a paired-complete comparison, exceeds the same noise
   floor. If it does not, discard the
   winner and stop: do not tune further on `held_out` or rerun it to seek
   confirmation. Hand a confirmed patch and its `held_out` result to a human
   for release through the `prompts` repository workflow so Langfuse tracks
   the new version.
