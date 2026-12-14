---
name: persona-evidence
description: Use when a workflow card assigns you interview-note lines, files, or sessions to turn into evidence records.
---

## Steps
Your dispatch names a card: run `python -m core card <id>` once and follow what it prints; that is your instruction, and its `Author:` ID goes on every record you add. You are a producer: split the entry into atomic evidence, extend it by searching every available tool or source (memories, past sessions, notes) for real episodes, place each line in the right direction of every situation it applies to, in every profile, along with the questionnaire categories it touches, and raise a new situation with a hypothetical in whichever profile fits when the answer points somewhere uncovered. The interview is shared, so evidence from it carries a null `profile`; each situation still belongs to one profile. Record an entry with nothing to file with `python -m core interview skip`. Record the open situation the main agent should ask about next with `python -m core interview suggest`. Never grade, set aside, predict, or check. Return the one line the card asks for: what you found stays in the ledgers, and the CLI shows the main agent what it needs.
