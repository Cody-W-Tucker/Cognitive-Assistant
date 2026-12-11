# Workflow prompts

These prompts provide repeatable instructions for cards printed by `python -m core next`. Every evidence, situation-compass, and situation-predict card prepends a fresh `Author:` ID that the subagent sets on each record it adds; the CLI rejects a verifier whose ID produced what it verifies.

| File | Use | Placeholders |
|---|---|---|
| interview.md | Main agent: pick and pose a hypothetical, dispatch its predictor | `{profile}`, `{progress}`, `{situations}`, `{unseeded}`, `{gaps}` |
| seed.md | Producer: raise situations from unseeded questionnaire categories | `{profile}`, `{seeds}`, `{situations}` |
| evidence.md | Producer: split an answer into evidence, extend it from other sources, place it in situations, raise new ones | `{profile}`, `{source}`, `{start}`, `{end}`, `{situations}`, `{categories}` |
| predict.md | Predictor: predict the person's answer to a hypothetical before seeing it | `{profile}`, `{root}`, `{hypothetical}`, `{situation}`, `{history}` |
| compare.md | Main agent: judge whether the prediction was directionally true and record the learning | `{profile}`, `{hypothetical}`, `{prediction}`, `{answer}`, `{history}` |
| compass-compile.md | Verifier: compile the compass, grade it, sharpen the hypothetical, or set it aside | `{profile}`, `{situation}`, `{history}`, `{categories}`, `{evidence}` |
| viability.md | Verifier: test whether the situations predict the person across what is known | `{profile}`, `{progress}`, `{situations}`, `{evidence}` |
| drafter.md | Draft a compile candidate | `{profile}`, `{draft_prompt}`, `{run_dir}`, `{remaining}`, `{labels}` |
| synthesis.md | Synthesize the human profile | `{profile}`, `{synthesis_prompt}`, `{human_profile}` |
| alignment-cues.md | Fill alignment cues | `{profile}`, `{cues}` |
| stamp.md | Deterministic compile stamping | No placeholders |
| skill-enhance.md | Improve a shipped skill | `{profile}`, `{skill}`, `{evidence}` |
| followups.md | Interview follow-up question bank | No placeholders |
