Profile: {profile}
Result: the compiled outputs matched {soul} of {total} cases; the control matched {control}.

Cases the compiled outputs missed:
{misses}

The blind test did not pass: every case must match, and the outputs must beat the control.

1. For each held-out miss, record what the person said with `python -m core interview add --root <root> --title "<short title> <case-ID>" --question "<the question>" --answer - --reading "<your tentative reading>"`, passing the person's words verbatim on stdin (see `interview.md` for the full loop). Name the situation root it belongs to (see `python -m core situation list`); pass no `--root` when none fits. Include the missed case ID in that title: it marks the held-out question as used, so later blind tests stop reusing it. Run `python -m core next` and let the evidence subagent file it into every profile it touches; the discovery loop resumes.
2. Once those entries are filed, or when there were no held-out misses, run `python -m core compile prepare --profile {profile}`. The new draft prompt lists every miss so the drafters capture it. If prepare refuses because the viability verdict went stale, run `python -m core next --profile {profile}` and finish the loop first.
3. When nothing missed but the control matched as often as the outputs, the outputs are not yet distinctive: the recompile must sharpen what is specific to this person, and the next case writer must pick hypotheticals that people answer differently. Tell the person.

A recompile changes the outputs, and changed outputs always get a fresh blind test.
