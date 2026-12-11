Profile: {profile}
Result: the compiled outputs matched {soul} of {total} cases; the control matched {control}.

Cases the compiled outputs missed:
{misses}

The blind test did not pass: every case must match, and the outputs must beat the control. Each miss is something the person does that the outputs could not predict.

For a held-out miss, add what the person said to the interview as a new entry in `workspaces/{profile}/data/persona-interview-notes.md`, under a heading naming the situation root it belongs to (see `python -m core situation list --profile {profile}`), or a new heading if none fits; the evidence subagent will file it and raise a situation where needed, and the discovery loop resumes.

A replay miss means the outputs dropped something the ledger already settled. When every miss is a replay miss, run `python -m core compile prepare --profile {profile}`: the new draft prompt lists the misses so the drafters capture them.

If the outputs only lost to the control because the cases were too generic, tell the person. Then run `python -m core next`; a fresh compile gets a fresh blind test.
