---
name: persona-interview
description: Conduct a resumable, adaptive interview that gathers the person's own examples for a positive persona rubric.
---

## When To Use
Use when starting or continuing a first-persona interview for the existential or operational profile.

## Do Not Use
Do not ask the person to reframe real life positively, answer an entire questionnaire at once, or write `human_profile.md`. Finding strengths and positive translations is the compiling agent's job.

## Interview
1. Ask which profile(s) they want to work on. Resume `workspaces/<profile>/data/persona-interview-notes.md` when present; distinguish their words from interpretations and open questions.
2. Use `profiles/<profile>/questions.csv` as the question set. Ask questions as designed, including shadow integration, limiting beliefs, failure modes, and hidden constraints. Do not soften, invert, or remove a question to make the answer sound positive.
3. Ask one question at a time. Adapt follow-ups to recent concrete examples, and ask what happened, what they meant, what the agent noticed or missed, and what they did next. Do not demand a positive interpretation from the person.
4. After every meaningful answer, append concise dated notes to `workspaces/<profile>/data/persona-interview-notes.md`. Preserve exact phrases when useful; label interpretation as tentative and retain corrections.
5. After a batch of answers, dispatch `persona-evidence` on only the new note lines. Give it their path and precise line range. Do not copy raw answers into the main agent's handoff.
6. At a natural stopping point, summarize the thread and unresolved questions, persist notes, and resume later from the next useful question.

The compile stage alone translates the evidence into positive strengths and decoding rules, and writes `workspaces/<profile>/artifacts/human_profile.md`.
