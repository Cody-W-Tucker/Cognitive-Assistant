Profile: {profile}
Result: the compiled outputs matched {soul} of {total} cases; the control matched {control}.

Cases the compiled outputs missed:
{misses}

The blind test did not pass: every case must match, and the outputs must beat the control.

1. For each held-out miss, add what the person said to the interview as a new entry in the shared interview notes, `workspaces/interview/data/persona-interview-notes.md`, under a heading naming the situation root it belongs to (see `python -m core situation list`), or a new heading if none fits. Include the missed case ID in that heading: it marks the held-out question as used, so later blind tests stop reusing it. Run `python -m core next` and let the evidence subagent file it into every profile it touches; the discovery loop resumes.
2. Once those entries are filed, or when there were no held-out misses, run `python -m core compile prepare --profile {profile}`. The new draft prompt lists every miss so the drafters capture it. If prepare refuses because the viability verdict went stale, run `python -m core next --profile {profile}` and finish the loop first.
3. When nothing missed but the control matched as often as the outputs, the outputs are not yet distinctive: the recompile must sharpen what is specific to this person, and the next case writer must pick hypotheticals that people answer differently. Tell the person.

A recompile changes the outputs, and changed outputs always get a fresh blind test.
