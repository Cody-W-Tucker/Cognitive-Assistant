# Workflow prompts

These prompts provide repeatable instructions for cards printed by `python -m core next`. Every evidence and situation-compass card prepends a fresh `Author:` ID that the subagent sets on each record it adds; the CLI rejects a verifier whose ID produced what it verifies.

| File | Use | Placeholders |
|---|---|---|
| interview.md | Main agent: ask one question that covers rows, open situation questions, and viability gaps | `{profile}`, `{progress}`, `{category_block}`, `{situations}`, `{gaps}` |
| evidence.md | Producer: file an entry's evidence and rows, search for context, raise hypothetical situations | `{profile}`, `{source}`, `{start}`, `{end}`, `{kind}`, `{situations}` |
| compass.md | Producer: create a situation from evidence when none exists | `{profile}`, `{evidence}` |
| compass-compile.md | Verifier: compile the compass, grade it, list open questions, or set it aside | `{profile}`, `{situation}`, `{evidence}` |
| viability.md | Verifier: decide whether the ledgers can compile a viable SOUL | `{profile}`, `{progress}`, `{rows}`, `{situations}`, `{evidence}` |
| drafter.md | Draft a compile candidate | `{profile}`, `{draft_prompt}`, `{run_dir}`, `{remaining}`, `{labels}` |
| synthesis.md | Synthesize the human profile | `{profile}`, `{synthesis_prompt}`, `{human_profile}` |
| alignment-cues.md | Fill alignment cues | `{profile}`, `{cues}` |
| stamp.md | Deterministic compile stamping | No placeholders |
| skill-enhance.md | Improve a shipped skill | `{profile}`, `{skill}`, `{evidence}` |
| followups.md | Interview follow-up question bank | No placeholders |
