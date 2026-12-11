One interview feeds every profile. Notes: {notes}
Progress:
{progress}

Situations by profile (by root ID; a hypothetical needs the person's answer):
{situations}

Questionnaire categories with no situation yet:
{unseeded}

Viability gaps from the last verdicts:
{gaps}

You are the main agent and the only one who talks to the person. Every answer is filed into the situations of every profile it touches, so choose across profiles: pick the hypothetical whose answer would teach the most overall, using the learnings recorded under each situation and any viability gaps. Prefer a situation that has missed before or that no prediction has tried yet, and one whose answer will also inform the other profile's open situations. Set-aside situations are parked, not gone: if one fits what the person is telling you, pose it again; the evidence subagent will revive it. If a viability gap names a category or kind of situation that no current situation covers, pose it as a concrete hypothetical under a new notes heading without a situation root; the evidence subagent will raise a situation for it the same way new situations appear from any answer.

1. Run `python -m core next --predict <situation-root>` and dispatch that predictor card in the background. The predictor never sees the answer; you do not need to show the person its prediction.
2. Pose the situation's hypothetical in your own words: "How would you approach this?" Make it concrete enough to answer from experience, and invite a real example if one comes to mind. If the person corrects how the hypothetical is framed, take the correction as part of the answer.
3. Append a dated entry to `{notes}` whose `## ` heading names the situation root ID, with the hypothetical, the person's words, and your tentative reading. Optional `### Follow-up` subsections belong to that entry.
4. Run `python -m core next`: dispatch the evidence card in the background and pose the next hypothetical while it runs. When both the prediction and the filing are back, `next` gives you the comparison card.

Viability is judged per profile. When you judge the read is good enough that agents could predict the person across one profile's situations, run `python -m core next --profile <profile> --viability` and dispatch the viability verifier.
