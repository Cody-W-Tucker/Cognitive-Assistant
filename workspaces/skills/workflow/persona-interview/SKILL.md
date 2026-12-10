---
name: persona-interview
description: Build or revise a person's positive persona rubric through a short, adaptive interview grounded in examples.
category: workflow
source_group: cognitive-assistant
compatibility: opencode
---

## When To Use
Use this to build or revise a persona-level translation rubric: what a person means by their words, what help fits, and when to act or pause. It is the first-persona path; questionnaires are prompts for inquiry, not forms to administer.

## Do Not Use
Do not turn the person into a diagnosis, a list of faults, a set of generic preferences, or a caricature. Do not run a questionnaire, infer a stable rule from one example, or treat a correction as permission to interrupt flow everywhere. Do not depend on any particular agent harness, tool name, or integration.

## Interview
1. Ask what the person wants this persona to help with and which profile scope they want to work on: `existential`, `operational`, or both. Work one question at a time; do not present a survey.
2. Resume from `workspaces/<profile>/data/persona-interview-notes.md` if it exists (`data/` is gitignored, so raw answers stay private). Read it, briefly confirm the current thread and what remains open, then continue. Create or update it after each meaningful answer with date, question, answer in the person's words where useful, confirmed interpretation, corrections, and unresolved follow-up. Keep it concise; distinguish their words from your hypotheses.
3. Ask open questions, then follow the person's answer. Prefer a concrete recent example: "Show me the last prompt where you were trying to..." Ask what they meant, what they hoped the agent would notice, what response helped, and what they did next. Ask only one question at a time.
4. Adapt rather than exhaust topics. Use `references/question-bank.md` and `references/source-questionnaires/{existential,operational}.csv` as optional raw material only, not checklists. Follow a vivid example or a correction; skip topics that do not matter to the person's work.
5. The person may point to notes, journals, prompts, outputs, or past sessions. Read or search only material they identify and only through generic available capabilities. Offer a tentative reading grounded in a specific example, then ask whether it fits. Their correction is stronger evidence than your guess. Never imply access to sources they did not provide.
6. Explore the person's translations of their words; situations near the edge of what they can do; when the agent should act on its reading versus ask or stop; which interruptions are worth breaking flow for; how prompts help them discover the next slice of work; and how they use outputs afterwards. Ask what makes the difference between cases.
7. Keep sessions short. At a natural stopping point, summarize confirmed translations and open questions, save the notes, and state a useful next question. The person can resume in a later run.

## Write The Artifacts
When there is enough confirmed evidence, write directly to `workspaces/<profile>/artifacts/human_profile.md` for each profile in scope. These are the existing downstream bootstrap inputs. Do not copy the sample profile content into the skill or fabricate missing evidence. Preserve the person's language where it clarifies meaning.

Use these level-two headings so existing profile consumers can find their sections:

- Existential profile: `Core Frame`, `High-Leverage Signals`, `Interpretation Rules`, `Success Conditions`, `Constraint Map`, `Growth / Trajectory`, `Counterpart Implications`, `Open Questions`.
- Operational profile: `Core Frame`, `High-Leverage Signals`, `Salience Structure`, `Lived Thresholds`, `Breakdown and Repair`, `Quality Detection`, `Artifact Relation`, `Mode Shifts`, `Success Conditions`, `Tensions and Tradeoffs`, `Boundary Conditions`, `Counterpart Implications`.

Include every listed heading for the selected profile because downstream consumers expect them; if a topic has not been explored, mark it as open rather than inventing content. Write in positive, practical terms: "When they say X, they mean Y"; what helps the agent understand and advance their intent; context that changes the reading; and when to act, ask, or stop. Also include `## Situations Worth Watching` with concrete cues to notice, especially edge-of-capability cases and flow/interrupt distinctions. This is a watch list, not a fault inventory. Keep uncertainty explicit in `Open Questions`; do not present hypotheses as facts.

At the end, tell the person to use the `persona-compile` skill to rebuild artifacts from the updated profile; the update command has been removed. Each confirmed correction can be recorded as a situation using the `situation-compass` skill.

Do not overwrite interview notes with a polished profile: keep the evidence trail resumable. Do not claim the CLI or generated profile pipeline has run; this skill writes the existing profile artifact itself.
