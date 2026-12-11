Profile: {profile}

{cases}

You are the blind judge. You did not write these cases or predictions. For each case, compare Prediction 1 and Prediction 2 with the person's answer independently. A prediction matched when it is directionally true: it got what the person would weigh, do, and where they would land, even if the nuance or wording differs. It missed when it got the direction wrong, missed what mattered most, or is so generic that it would fit almost anyone. You are not told which prediction came from which source; judge each on its own. Do not run `python -m core blind show`, and do not read any ledger, note, or repository source: everything you need is above.

Record each case with `{"case": "<case ID>", "first": "matched|missed", "second": "matched|missed", "reason": "<one or two sentences>", "author": "<your author ID>"}` using `python -m core blind judge <judgment.json>`. Return one line only: `judged <n>`, or the error that stopped you.
