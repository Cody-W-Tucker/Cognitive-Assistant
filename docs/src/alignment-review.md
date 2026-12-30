# Review past turns and alignment

Alignment review turns real missteps from your Langfuse traces -- especially turns where an agent delivered the wrong mode -- into held lessons and corrected outputs.

```mermaid
flowchart LR
    person["You"] -->|"asks for a review"| skill["Alignment interview skill"]
    skill -->|"reads candidate turns and context"| tools["Alignment tools"]
    tools -->|"pulls queue from"| langfuse["Langfuse traces"]
    skill -->|"runs each case through"| loop["Shared interview loop"]
    loop -->|"checks the lesson edge with"| worker["Fresh worker"]
    loop -->|"records held lessons in"| langfuse
    loop -->|"keeps case state under"| store["Interview store"]
    skill -->|"asks about high-value cases"| person
```

| Part | How it's set up now | Lives in |
| --- | --- | --- |
| Alignment interview skill | Triages candidates from Langfuse and asks you only about high-value cases. | [SKILL.md](../../.agents/skills/alignment-interview/SKILL.md) |
| Alignment tools | Read context, discover mismatches, score learning value and record corrections in Langfuse. | [alignment_tools.py](../../interview/alignment_tools.py) |
| Shared interview loop | Runs the account, lesson, compass, blind prediction and compare steps. | [SKILL.md](../../.agents/skills/interview/SKILL.md), [loop.py](../../interview/loop.py) |
| Interview store | Keeps cases and notes under `$CA_HOME`, scoped by working directory. | [store.py](../../interview/store.py) |
| OpenCode interview plugin | Exposes the interview operations inside OpenCode. | [persona/driver/](../../persona/driver/) |

## How a review session works

Ask your agent to run an alignment interview. It pulls candidate turns from Langfuse, handles clear triage automatically and brings ambiguous or high-signal turns to you in conversation.

For each case, you react to what the agent actually did versus what you wanted. The shared interview loop checks your reaction against counterexamples and blind predictions until the lesson holds, then produces a corrected output grounded in that case.

## Reusing the interview loop

Persona, project and alignment interviews share the same subject-neutral interview engine and OpenCode plugin. State stays scoped per working directory under `$CA_HOME`, so an alignment review never mixes with a persona or project interview.
