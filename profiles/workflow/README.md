# Workflow prompts

These prompts provide repeatable instructions for cards printed by `python -m core next`. Every evidence, situation-compass, situation-predict, and blind-test card prepends a fresh `Author:` ID that the subagent sets on each record it adds; the CLI rejects a verifier whose ID produced what it verifies.

| File | Use | Placeholders |
|---|---|---|
| interview.md | Main agent: pick and pose a hypothetical from any profile, dispatch its predictor | `{notes}`, `{progress}`, `{situations}`, `{unseeded}`, `{gaps}` |
| seed.md | Producer: raise situations from unseeded questionnaire categories | `{profile}`, `{seeds}`, `{situations}` |
| evidence.md | Producer: split an answer into evidence, extend it from other sources, place it in every profile's situations, raise new ones | `{source}`, `{start}`, `{end}`, `{situations}`, `{categories}` |
| predict.md | Predictor: predict the person's answer to a hypothetical before seeing it | `{profile}`, `{root}`, `{hypothetical}`, `{situation}`, `{history}` |
| compare.md | Main agent: judge whether the prediction was directionally true and record the learning | `{hypothetical}`, `{prediction}`, `{answer}`, `{history}` |
| compass-compile.md | Verifier: compile the compass, grade it, sharpen the hypothetical, or set it aside | `{profile}`, `{situation}`, `{history}`, `{categories}`, `{evidence}` |
| viability.md | Verifier: test whether the situations predict the person across what is known | `{profile}`, `{progress}`, `{situations}`, `{evidence}` |
| blind-cases.md | Case writer: held-out hypotheticals for the blind test | `{profile}`, `{needed}`, `{cases}`, `{earlier}`, `{categories}` |
| blind-predict.md | Blind predictor reading only the compiled outputs | `{profile}`, `{arm}`, `{artifacts}`, `{cases}` |
| blind-control.md | Control predictor with no knowledge of the person | `{profile}`, `{arm}`, `{cases}` |
| blind-ask.md | Main agent: pose held-out hypotheticals, record answers in the blind notes | `{profile}`, `{cases}`, `{notes}` |
| blind-judge.md | Blind judge of unlabeled predictions against the answer | `{profile}`, `{cases}` |
| blind-misses.md | Main agent: route blind test misses back into the loop | `{profile}`, `{misses}`, `{soul}`, `{control}`, `{total}` |
| drafter.md | Draft a compile candidate | `{profile}`, `{draft_prompt}`, `{run_dir}`, `{remaining}`, `{labels}` |
| synthesis.md | Synthesize the human profile | `{profile}`, `{synthesis_prompt}`, `{human_profile}` |
| alignment-cues.md | Fill alignment cues | `{profile}`, `{cues}` |
| stamp.md | Deterministic compile stamping | No placeholders |
| skill-enhance.md | Improve a shipped skill | `{profile}`, `{skill}`, `{evidence}` |
| followups.md | Interview follow-up question bank | No placeholders |
