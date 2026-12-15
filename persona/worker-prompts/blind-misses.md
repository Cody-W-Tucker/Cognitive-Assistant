Profile: {profile}
Run: {run}

You are an independent reviewer after blind scoring. Compare these misses with
the compiled outputs and `python -m core evidence list --profile {profile}`.
Use `python -m core blind show --profile {profile} --json` for the affected
cases only. Do not change scores or inspect unrelated held-out answers.

{misses}

Choose one next action for the batch:
- `review` if the question or judgment is ambiguous or invalid. Explain what needs human review.
- `interview` only if the evidence lacks a decision rule. Identify one missing distinction in reason, with the case ID and one targeted question. Prefer filing an existing held-out answer to asking again.
- `recompile` when the evidence already explains the behavior. Name the missing, weak or conflicting rule and where to repair it. Generalize; do not encode the test answer.

Record `{"profile":"{profile}","run":"{run}","action":"recompile|interview|review","reason":"<diagnosis>","author":"<your author ID>"}` with `python -m core blind diagnose <diagnosis.json>`. Return only the action or error.
