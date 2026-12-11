Profile: {profile}
Hypothetical: {hypothetical}

Prediction (recorded before the answer):
{prediction}

The person's answer:
{answer}

Earlier checks for this situation:
{history}

Compare the prediction with the answer. It matched when it is directionally true: it got what the person would weigh, do, and where they would land, even if the nuance or wording differs. It missed when it got the direction wrong or missed what mattered most. Use `void` when the CLI reports the answer entry was written before the prediction, or when the person never answered this hypothetical; a void check closes the prediction without counting.

Record the verdict with the command on this card. The learning is one or two sentences on what the answer showed that the prediction did or did not capture; it guides the next predictor and the compass compiler. You do not need to tell the person the prediction or the verdict. Then run `python -m core next --profile {profile}`.
