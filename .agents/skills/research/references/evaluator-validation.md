# Validate the measurement

Give an independent reviewer the frozen definition and fresh cases without
the detector verdict or experimental arm. Include matches and nonmatches.
Use human labels for subjective intent. Resolve disagreements against the
rubric and report unresolved cases separately.
Keep labels tied to case IDs. If only aggregate confirmations are available,
do not infer which cases matched or count unreviewed hits as false positives.

On a representative labeled set, count true and false positives and
negatives. Report precision (true positives / all predicted positives) and
recall (true positives / all actual positives). A zero denominator is
unknown. Reviewing only hits cannot establish recall. Do not pool enriched
samples into population estimates without correcting for selection.

Set acceptable error for the decision before scoring. Check errors by task
type. Pipe the labeled cases and declared thresholds to `ca-research calibrate`
to compute confusion counts, precision, recall, specificity, Cohen's kappa,
per-stratum breakdowns, optional Rogan-Gladen prevalence correction, and the
calibration gate (`calibrated`, `failed`, or `provisional`). If the rule fails,
revise on development cases and validate on a new holdout. Without fresh
evidence, mark it provisional and defer the decision.
