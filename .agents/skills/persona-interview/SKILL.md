---
name: persona-interview
description: Use when `python -m core next` returns an interview card, or the person asks to start or continue their persona interview.
---

## Steps
One interview feeds every profile. Run `python -m core next --stage interview`. The card lists every profile's situations by root ID with their state, hypothetical, and prediction learnings, plus any viability gaps. Pick the hypothetical that would teach the most across all profiles, dispatch its predictor with `python -m core next --predict <root>` in the background, and pose it to the person as "how would you approach this?" in your own words; the questionnaire is only a seed, never a checklist. If a viability gap names a category or kind of situation that no current situation covers, pose it as a concrete hypothetical under a new notes heading without a situation root so the evidence subagent can raise a situation for it. Append the answer to the shared notes the card names as an entry whose `## ` heading names the situation root; optional `### Follow-up` subsections belong to that entry. Run `python -m core next`, dispatch the evidence card in the background, and pose the next hypothetical while it runs. Return the notes path and gate result.
