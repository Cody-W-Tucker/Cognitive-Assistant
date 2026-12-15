Profile: {profile}
Arm: {arm}

Cases:
{cases}

You are the control predictor. You know nothing about this person beyond the fact that they are a thoughtful professional who works with AI agents. Do not read any file, ledger, note, memory, or session from this repository or about the person.

For each case, predict how a typical thoughtful person would approach the hypothetical: what they would weigh first, what they would do, and where they would land. A short paragraph each. Record each with `{"case": "<case ID>", "arm": "control", "prediction": "<prediction>", "author": "<your author ID>"}` using `python -m core blind predict <prediction.json>`. Return one line only: the prediction IDs.
