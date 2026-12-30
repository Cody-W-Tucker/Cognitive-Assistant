# Find adjacent capabilities and boundaries

Beyond fixing bugs, you can ask your agent to spot high-leverage next steps already sitting one move away inside your existing work.

```mermaid
flowchart LR
    person["You"] -->|"asks what is adjacent"| capability["Capability skill"]
    person -->|"asks where work hits a limit"| boundary["Boundary skill"]
    capability -->|"samples and contrasts"| research["Research protocol and CLI"]
    boundary -->|"samples, matches and probes"| research
    research -->|"reads traces from"| langfuse["Langfuse"]
    research -->|"returns numbered options"| person
```

| Part | How it's set up now | Lives in |
| --- | --- | --- |
| Capability skill | Finds abilities one demonstrated intervention away from working. | [SKILL.md](../../.agents/skills/capability/SKILL.md) |
| Boundary skill | Finds handoffs people or systems need across a limit in their work. | [SKILL.md](../../.agents/skills/boundary/SKILL.md) |
| Opportunity matcher | Joins independently observed needs to demonstrated capabilities without scoring demand. | [opportunities.py](../../langfuse/opportunities.py) |
| Research CLI | Samples, contrasts, validates and generates alternatives over trace evidence. | [research.py](../../langfuse/research.py) |

## Adjacent capabilities

Ask what new ability your existing tools and demonstrated habits could unlock with one intervention. Your agent looks at real Langfuse traces for deferred ambitions, repeated manual bridges and parts that already work separately, then returns ranked options showing what each move unlocks and how to verify it.

## Crossing boundaries

Ask where work hits a limit between people, tools or systems, or how to carry an idea into another audience's world. Your agent studies observed workarounds in the recipient's own terms before checking supply, surfacing concrete handoffs rather than guessed demand.

## What to expect

Both routes stay read-only and stateless during discovery. They never auto-apply changes or gate a small try: you receive numbered, independently executable options with trace evidence and decide which one to build.
