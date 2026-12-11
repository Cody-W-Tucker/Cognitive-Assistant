# Workflow prompts

These prompts provide repeatable instructions for cards printed by `python -m core next`.

| File | Use | Placeholders |
|---|---|---|
| interview.md | Ask and record an interview question | `{profile}`, `{category}`, `{goals_elements}`, `{question}` |
| evidence.md | Record evidence from notes | `{profile}`, `{source}`, `{start}`, `{end}` |
| compass.md | Create a situation from unlinked evidence | `{profile}`, `{evidence}` |
| compass-compile.md | Semantically compile compass directions and assign a reasoned grade | `{profile}`, `{situation}`, `{evidence}` |
| compass-north.md | Brief the north direction | `{profile}`, `{situation_id}`, `{situation_statement}`, `{evidence_ids}`, `{evidence}` |
| compass-west.md | Brief the west direction | `{profile}`, `{situation_id}`, `{situation_statement}`, `{evidence_ids}`, `{evidence}` |
| compass-east.md | Brief the east direction | `{profile}`, `{situation_id}`, `{situation_statement}`, `{evidence_ids}`, `{evidence}` |
| compass-south.md | Brief the south direction | `{profile}`, `{situation_id}`, `{situation_statement}`, `{evidence_ids}`, `{evidence}` |
| drafter.md | Draft a compile candidate | `{profile}`, `{draft_prompt}`, `{run_dir}`, `{remaining}`, `{labels}` |
| synthesis.md | Synthesize the human profile | `{profile}`, `{synthesis_prompt}`, `{human_profile}` |
| alignment-cues.md | Fill alignment cues | `{profile}`, `{cues}` |
| stamp.md | Deterministic compile stamping | No placeholders |
| skill-enhance.md | Improve a shipped skill | `{profile}`, `{skill}`, `{evidence}` |
| followups.md | Interview follow-up question bank | No placeholders |
