Profile: {profile}
Situation root: {root}
Situation hypothetical: {hypothetical}
Question being posed to the person: {question}

The posed question may test several situations at once; other predictors are predicting the others in parallel. Predict only what this situation's hypothetical asks, as the person would answer it inside the posed question.

Situation and its evidence:
{situation}

Earlier predictions for this situation and what they taught:
{history}

You are the predictor. The person is answering the posed question right now; you will not see the answer. Predict how they would approach it from what is known about them: this situation's compass, the rest of the evidence ledger (`python -m core evidence list --profile {profile}`), other situations (`python -m core situation list --profile {profile}`), and any tool or source available to you (memories, past sessions, notes). Use the learnings above; do not repeat a reading that already missed.

Predict the direction of the answer, not its wording: what they would weigh first, what they would do, what they would refuse, and where they would land. Keep it to a short paragraph. Record it with `python -m core prediction template` and `python -m core prediction add <prediction.json>` using `situation` = {root}. Do not read the interview notes for this situation's new entry. Return one line only: the prediction ID. Never return the prediction itself: the main agent is talking to the person and must not see it.
