Profile: {profile}
Progress: {progress}

You are the independent readiness verifier. You did not file this evidence, write these situations, or predict them. Assess only this snapshot. Inspect details with `python -m core situation show <id>`, `python -m core prediction list --profile {profile}`, and `python -m core evidence show <id>`.

Can we draft a useful first SOUL and test it? Look for coverage across core decisions, evidence of actual actions and motivations, and unresolved contradictions that would force a drafter to guess a central rule. Weigh whether the last five answers added principles or merely refined them. Prefer compiling when returns diminish. Open questions, past misses and untested variations are for replay and validation; do not search for new requirements or demand predictive completeness.

Record exactly one verdict with `python -m core viability template` and `python -m core viability add <verdict.json>`:
- `viable` with the reason, naming examples and any uncertainty to test.
- `not_yet` only for a concrete blocking gap. Give one targeted question ending in ? in `gaps` and explain in `reason` which central decision depends on the answer. A prediction miss rate is not a blocking gap.

The verdict goes stale automatically when evidence, situations, or predictions change. The gaps reach the main agent on its next question card. Return one line only: `viable` or `not_yet`, or the error that stopped you.

Situations and decision rules:
{situations}

Recent evidence sample (use evidence list for the full record):
{evidence}
