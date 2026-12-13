# Workflow prompts

These prompts provide repeatable instructions for cards printed by `python -m core next`. Every evidence, situation-compass, situation-predict, and blind-test card prepends a fresh `Author:` ID that the subagent sets on each record it adds; the CLI rejects a verifier whose ID produced what it verifies. The CLI writes each filled subagent prompt to `$CA_HOME/cards/` and the main agent dispatches only its ID; every subagent prompt asks for one line back, because what subagents record reaches the main agent on its next question card.

| File | Use | Placeholders |
|---|---|---|
| interview.md | Main agent: digest of open situations and suggested next moves; pick a cluster across profiles, pose one question, dispatch their predictors | `{notes}`, `{progress}`, `{suggest}`, `{open}`, `{recent}`, `{suggestions}`, `{unseeded}`, `{gaps}` |
| seed.md | Producer: raise situations from unseeded questionnaire categories | `{profile}`, `{seeds}`, `{situations}` |
| evidence.md | Producer: split an answer into evidence, extend it from other sources, place it in every profile's situations, raise new ones | `{source}`, `{start}`, `{end}`, `{situations}`, `{categories}` |
| predict.md | Predictor: predict the person's answer for one situation a posed question tests, before seeing it | `{profile}`, `{root}`, `{hypothetical}`, `{question}`, `{situation}`, `{history}` |
| compare.md | Comparer subagent: judge every prediction an answer tested and record each learning | `{answer}`, `{predictions}` |
| compass-compile.md | Verifier: compile the compass, grade it, sharpen the hypothetical, or set it aside | `{profile}`, `{situation}`, `{history}`, `{categories}`, `{evidence}` |
| viability.md | Verifier: test whether the situations predict the person across what is known | `{profile}`, `{progress}`, `{situations}`, `{evidence}` |
| blind-cases.md | Case writer: held-out hypotheticals for the blind test | `{profile}`, `{needed}`, `{cases}`, `{earlier}`, `{categories}`, `{boundaries}`, `{tie}` |
| blind-predict.md | Blind predictor reading only the compiled outputs | `{profile}`, `{arm}`, `{artifacts}`, `{cases}` |
| blind-control.md | Control predictor with no knowledge of the person | `{profile}`, `{arm}`, `{cases}` |
| blind-ask.md | Main agent: pose held-out hypotheticals, record answers in the blind notes | `{profile}`, `{cases}`, `{notes}` |
| blind-judge.md | Blind judge of unlabeled predictions against the answer | `{profile}`, `{cases}` |
| blind-misses.md | Independent diagnosis of scored misses | `{profile}`, `{misses}`, `{run}` |
| adjustment.md | Generalize representation misses into evidence-backed adjustments | `{profile}`, `{run}`, `{diagnosis}`, `{cases}` |
| adjustment-review.md | Verify coverage in the compiled artifacts | `{profile}`, `{snapshot}`, `{rules}`, `{targets}` |
| drafter.md | Draft a compile candidate | `{profile}`, `{draft_prompt}`, `{run_dir}`, `{remaining}`, `{labels}` |
| drafter-finish.md | Finish an interrupted compile candidate | `{profile}`, `{draft_prompt}`, `{candidate}` |
| synthesis.md | Synthesize the human profile | `{profile}`, `{synthesis_prompt}`, `{human_profile}` |
| alignment-cues.md | Fill alignment cues | `{profile}`, `{cues}` |
| stamp.md | Deterministic compile stamping | No placeholders |
| skill-enhance.md | Improve a shipped skill | `{profile}`, `{skill}`, `{evidence}` |
| followups.md | Interview follow-up question bank | No placeholders |
