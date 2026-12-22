# Skills System

Persona skills live in two places with different jobs:

- `.agents/skills/persona-interview/SKILL.md` runs this repository's persona
  loop. It is the only persona loop skill: workers get their instructions from
  a card (see [Worker cards](#worker-cards)).
- `.agents/skills/interview/SKILL.md` runs the generic, subject-neutral
  interview loop through the `interview` CLI; see
  [Reusable interview capability](../decisions/interview-capability.md).
- `skills/<slug>/SKILL.md`, in the public prompts
  repository, contains skills delivered for downstream agent use.
  A specialist bot keeps its own skills under
  `bots/<name>/skills/<slug>/SKILL.md`; see [Workspaces](workspaces.md).

The `research`, `experiment`, `boundary` and `capability` skills live
alongside `persona-interview` in this repository's `.agents/skills/`.
`boundary` is their stateless partner: it looks for a missed connection
across a limit, inside successful work as well as in stalled handoffs.
`capability` finds an ability one intervention away from demonstrated parts.
`research`, `boundary` and `capability` follow a shared empirical protocol
using `ca-research` and return numbered, independently executable
interventions, reporting limit, mechanism, action, unlock, evidence,
verification and uncertainty for each. They cite trace IDs, leave traces
in Langfuse, and keep implementations and private records downstream.
For the command and tracing modules,
see [Harness integration](../../../harness/STRATEGY.md).

[`alignment-interview`](../../../.agents/skills/alignment-interview/SKILL.md)
also lives in this repository's `.agents/skills/`, and this repository
selects its consumer in `.interviews/consumers.json`. It triages the CA
routing review queue and mode mismatches for learning value. Low-value
cases get an `agent_triage` record from the agent alone. Held lessons
become Langfuse corrected outputs from the person's confirmed account,
with lesson and verdict read from the case. It never promotes a dataset
item.

Each shipped skill in the prompts repository's `skills/` requires `name` and a `description`
that starts with "Use " and states when to load the skill (enforced by
`persona/core/skill_engine.py`). The description is what a harness reads to decide
whether to load a skill, so it carries the trigger; the body says what to do.

Optional `invocation: agent|human` defaults to `agent`;
human-invoked skills must also set `disable-model-invocation: true`.

## Worker cards

`persona-interview` runs the workflow driver and dispatches each task to a
fresh subagent with a card ID. The subagent runs `python -m core card ID`,
which prints its complete instructions. A worker needs no skill; a rule a
worker must follow belongs in its card prompt.

Card prompts live in `persona/worker-prompts/`, with their purposes listed in
its [README](../../../persona/worker-prompts/README.md). The workflow fills their
placeholders from profile, note and ledger state and writes the result to
`$CA_HOME/cards/`. Each card has a role, set in `persona/core/work_cards.py`:

| Role | Work |
| --- | --- |
| `evidence` | Split an answer into evidence and place it in situations |
| `predict` | Predict an answer before seeing it |
| `compass` | Seed situations, compare predictions, compile a compass, judge readiness |
| `compile` | Draft and synthesize profiles and alignment artifacts; receives active adjustments |
| `blind` | Write, predict, judge and diagnose blind cases; write and review adjustments |
| `skill` | Repair or enhance one shipped skill |

`evidence`, `predict`, `compass` and `blind` cards carry an `Author:` ID, which
the CLI uses to reject a verifier that produced what it verifies.
