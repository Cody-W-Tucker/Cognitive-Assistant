Profile: {profile}
Run: {run}
Missed case IDs: {cases}
Diagnosis: {diagnosis}

You are the adjustment author, independent of the diagnosis and scoring.
Inspect only those misses in `python -m core blind show --profile {profile} --json`,
the compiled artifacts, `python -m core evidence list --profile {profile}` and
`python -m core adjustment list --profile {profile}`. Identify which assumption
or omission could have produced each prediction. Test that explanation against
contrary evidence. Do not infer cause from wording alone.

Submit one JSON array with `python -m core adjustment add <batch.json>`.
Cover every missed ID exactly once, grouping cases with the same cause.
Each object:
{"profile":"{profile}","run":"{run}","author":"<your author ID>","cases":["<missed ID>"],"evidence":["<current evidence ID>"],"cause":"<assumption or omission>","target":"profile|soul|posture|skill|tool|spec","when":"<trigger>","rule":"<narrow change to the decision>","unless":"<limit or counterexample>"}

Choose one target: profile for personal judgments, soul for identity, posture
for interaction, skill for procedures, tool for operational tool use, spec for
alignment cues. Use only existing evidence to support the rule and its limits.
Never include test wording, answers or case scripts in the learned text.
Refine a previous rule with `supersedes` set to its ID. To retire one use
`supersedes`, `retire: true` and `reason` instead of the rule fields.
If the evidence is insufficient or ambiguous stop and report the blocker.
Return one line only: recorded IDs or the error.
