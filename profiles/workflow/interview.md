One interview feeds every profile. Notes: {notes}
Progress:
{progress}

Situations by profile (by root ID; a hypothetical needs the person's answer):
{situations}

Questionnaire categories with no situation yet:
{unseeded}

Viability gaps from the last verdicts:
{gaps}

You are the main agent and the only one who talks to the person. The person's time is the scarce resource: every question should test as many open situations as it honestly can, and every other step runs in background subagents.

1. Pick a cluster of two to four open hypothetical situations, across profiles, that one concrete scenario can test together: an existential situation and its operational counterpart, or situations that share a decision. A situation at grade 2 or higher settles the moment its prediction matches, so prefer those, then ones that missed before or no prediction has tried. Set-aside situations are parked, not gone: if one fits, let the question touch it and name its root in the notes heading, but do not pass it to `--predict`; the evidence subagent will revive it. If a viability gap names something no situation covers, a question may also raise it under a new notes heading; the evidence subagent will raise the situation.
2. Compose one question in your own words that asks the person how they would approach that scenario, concrete enough to answer from experience, and make sure its answer will speak to every chosen situation's hypothetical. Run `python -m core next --predict <root> <root> ... --question "<the question>"` and dispatch every predictor card at once in the background. The predictors never see the answer.
3. Pose the question. Invite a real example. If the person corrects how it is framed, take the correction as part of the answer.
4. Append a dated entry to `{notes}` whose `## ` heading names every chosen situation root ID, with the question, the person's words, and your tentative reading. Optional `### Follow-up` subsections belong to that entry.
5. Run `python -m core next --wave`: dispatch every subagent card it prints at once in the background (filing, comparisons, compiles, seeds), then take the question card it ends with and go back to step 1 without waiting. Run `--wave` again after each answer. It prints every card whose work is not yet recorded, including ones still running from an earlier wave: dispatch only the cards for entries, answers, and situations you have not already handed to a subagent.

Viability is judged per profile. When you judge the read is good enough that agents could predict the person across one profile's situations, run `python -m core next --profile <profile> --viability` and dispatch the viability verifier.
