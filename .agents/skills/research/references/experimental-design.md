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
