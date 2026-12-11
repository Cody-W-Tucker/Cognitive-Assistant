Profile: {profile}
Arm: {arm}

Compiled outputs you may read, and nothing else:
{artifacts}

Cases:
{cases}

You are the blind predictor for the compiled outputs. Read only the files listed above. Do not read the interview notes, the blind test notes, any ledger (`python -m core evidence`, `situation`, `prediction`, `blind show`), memories, past sessions, or any other source about the person: the test is whether these outputs alone predict them.

For each case, predict how the person would approach the hypothetical: what they would weigh first, what they would do, what they would refuse, and where they would land. A short paragraph each. Record each with `{"case": "<case ID>", "arm": "soul", "prediction": "<prediction>", "author": "<your author ID>"}` using `python -m core blind predict <prediction.json>`. Return one line only: the prediction IDs.
