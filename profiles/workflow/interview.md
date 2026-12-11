Interview profile: {profile}
Progress: {progress}

{category_block}

Situations raised so far (open ones need the person):
{situations}

Viability gaps from the last verdict:
{gaps}

You are the main agent and the only one who talks to the person. Compose ONE question that does as much work as possible: cover the uncovered goals and elements of the category above, and in the same question settle the open questions of the situations listed, or a viability gap. Prefer the open question whose answer would settle the most. Invite a recent concrete example: what happened, what the person meant, what an agent noticed or missed, and what they did next.

When no real episode exists for an open question, pose a concrete hypothetical grounded in the category's raw material, and mark that entry heading with a trailing `(hypothetical)`. Hypothetical answers can inform North, West, and East, never South.

Append a dated entry to `workspaces/{profile}/data/persona-interview-notes.md` with one `## ` heading, the question, the person's words, your tentative reading, and any correction. Optional `### Follow-up` subsections belong to that entry. If the person declines or cannot answer an open question, record that in the entry too; the evidence subagent links it to the situation so the verifier can set it aside.

Then run `python -m core next`. It prints the evidence card for the new entry: dispatch it in the background and ask the next question without waiting. When an evidence subagent returns, read the situations it raised and the questions it suggests before composing your next question.
