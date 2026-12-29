# Turn live agent work into compounding capability

Working with coding agents surfaces recurring friction, promising ideas and personal preferences every day. Without a way to measure what actually helps, advice piles up in prompts and goes stale with the next model.

Cognitive-Assistant is the applied research toolkit and integration layer that lets you investigate, measure and refine how agents work alongside real projects.

## The loop

You work normally while your harnesses trace turns, prompt versions and tool calls into Langfuse. When you notice friction, test an idea or sharpen your persona, your agent gathers evidence from real sessions, evaluates changes independently and routes each proven lesson to the lightest mechanism that holds it. Finished products live downstream in their own repositories while this library stays stateless.

```mermaid
flowchart LR
    live["<b>Live work</b><br/>Harnesses trace turns,<br/>versions & scores to Langfuse"]
    study["<b>Research & interviews</b><br/>Sample evidence, calibrate judges,<br/>run experiments & interviews"]
    place["<b>Lightest mechanism</b><br/>Deterministic check, skill,<br/>prompt, persona or removal"]
    live --> study --> place
    place -. "Shipped downstream" .-> live
```

## How it works

| Principle | Here |
| --- | --- |
| Rigor alongside productivity | Real work keeps moving while evaluation runs on demand; nothing gatekeeps your shipping. |
| Evidence over advice | Findings graduate to the lightest mechanism that holds them: command guard, lint rule, skill or prompt. |
| Independent evaluation | The agent that builds a change never grades it; judges calibrate against human labels before counting. |
| Honest verdicts | Removing an unhelpful capability is a win, and an inconclusive study stays inconclusive. |
| Stateless library | Personal state stays in `$CA_HOME`, traces stay in Langfuse and finished artifacts live in downstream repos. |

Read the manual by what you want to do:

- **Applied research:** [investigate agent behavior](research.md), [run a live experiment](experiments.md), [find opportunities](opportunities.md).
- **Interviews & persona:** [outline a project](project-interview.md), [shape your persona](persona-interview.md), [compile and publish artifacts](persona-publishing.md), [review past turns](alignment-review.md).
- **Observability & downstream:** [read Langfuse traces and scores](observability.md), [refine a playbook](playbook-methods.md), [connect a downstream repo](downstream-wiring.md).
