---
name: persona-interview
description: Conduct a resumable, adaptive interview that gathers the person's own examples for a persona rubric.
---

## When To Use
Use when starting or continuing a persona interview for the existential or operational profile.

## Interview
1. Ask which profile they want to work on: `existential`, `operational`, or both.
2. Open `workspaces/<profile>/data/persona-interview-notes.md`. If it exists, read it, tell the person where the thread left off, and continue from the next open question.
3. Take the next question from `profiles/<profile>/questions.csv` and ask it exactly as written, one question at a time. The shadow integration, limiting belief, failure mode and hidden constraint questions are part of the design; ask them as they are.
4. Follow the answer with a request for a recent concrete example: what happened, what they meant, what the agent noticed or missed, and what they did next. `references/question-bank.md` has follow-up prompts.
5. After each answer, append a dated entry to the notes file: the question, the person's words (verbatim where it matters), your tentative reading marked as such, and any correction they made.
6. After every few answers, dispatch a `persona-evidence` subagent with the notes path and the line range of the new entries. Keep its returned evidence IDs and counts.
7. At a natural stopping point, summarize what was covered and what remains open, save the notes, and name the next question for the following session.
8. When the person is done for now, return to `persona-workflow` and run `python -m core doctor --stage interview`.

The compile stage turns this evidence into the person's strengths and decoding rules and writes `workspaces/<profile>/artifacts/human_profile.md`.
