# Review past turns and alignment

Alignment review turns real missteps from your Langfuse traces -- especially turns where an agent delivered the wrong mode -- into held lessons and corrected outputs.

## How a review session works

Ask your agent to run an alignment interview. It pulls candidate turns from Langfuse, handles clear triage automatically and brings ambiguous or high-signal turns to you in conversation.

For each case, you react to what the agent actually did versus what you wanted. The shared interview loop checks your reaction against counterexamples and blind predictions until the lesson holds, then produces a corrected output grounded in that case.

## Reusing the interview loop

Persona, project and alignment interviews share the same subject-neutral interview engine and OpenCode plugin. State stays scoped per working directory under `$CA_HOME`, so an alignment review never mixes with a persona or project interview.

## How it's built

- [Alignment interview skill](../../.agents/skills/alignment-interview/SKILL.md)
- [Alignment tools](../../interview/alignment_tools.py)
- [Shared interview loop](../../interview/loop.py)
- [OpenCode interview plugin](../../persona/driver/)
