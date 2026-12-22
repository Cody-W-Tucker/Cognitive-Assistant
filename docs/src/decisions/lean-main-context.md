# Lean main-agent context

> Superseded in part by [bounded discovery](bounded-discovery.md): the CLI now schedules independent readiness reviews and enforces retry limits, so the suggested next moves no longer merely advise and the viability decision no longer rests with the main agent, and the legacy card CLI and driver described below have been removed. See the [CLI reference](../persona/cli-reference.md#doctor) for current thresholds.

Decided 2026-12-11. Extends [parallel interview turns](parallel-interview.md).

## Decision

The main agent's context is the costly one, so it carries only what the
conversation needs.

- A subagent card prints only its card ID and a Dispatch line. The CLI writes
  the filled prompt, commands, and author to `$CA_HOME/cards/ID.json`; the
  subagent reads it with `python -m core card ID`, which marks it claimed. The
  ID comes from what the card is for, so a wave that reprints pending work
  gives the same card, and a claimed one is shown as running.
- Every subagent prompt asks for one line back. A predictor returns only its
  prediction ID, so the main agent never sees a prediction while talking to
  the person. The evidence subagent records the open situation to ask next
  with `interview suggest` instead of explaining it.
- The question card is a digest from the ledgers: progress, suggested next
  moves, open situations ranked with each one's last learning, recently
  changed situations, suggested hypotheticals, unseeded categories, and
  viability gaps. Settled and set-aside situations are counts.
- A situation is open when it is `hypothetical`. The card ranks grade 2 or
  higher and complete first (a match settles it; those that missed before
  come after the rest), then situations below grade 2, which mostly gather
  evidence, then situations a posed question is already testing.
- When the latest two predictions of a situation's current hypothetical both
  missed, the card drops it, `next --wave` sends it to a compiler, and the
  compiler rewrites the hypothetical or sets the situation aside. The CLI
  rejects a compiled record that keeps it, so the compile card cannot repeat.
- Suggested next moves advise the main agent and never gate it: viability
  when no open situation is left, after 8 questions since the last verdict, or
  when the last 3 questions matched nothing while most situations are settled; a change
  of direction when 3 questions matched nothing otherwise; and real episodes
  when every open situation is below grade 2.

## Why

The person said:

> "I just noticed a pretty large amount of usage, and I'm surprised by that,
> because the submodels we were using were very small and cheap ... Can we
> possibly make the sub agents not report large context dumps back to the
> main agent and only write it somewhere else? So that the CLI can surface
> what the main agent needs to see."

> "Should we have a turn limit that automatically suggests via the CLI a
> viability check? And can that give a distinction on where to go next if the
> main model gets stuck in a loop?"

Measured on the live ledger, the question card alone was about 25 KB every
turn, each evidence card embedded the same listing again, and the main agent
retyped every subagent prompt verbatim. With cards behind IDs and the digest,
the question card is about 13 KB and a subagent card a few lines. The viability
decision stays with the main agent, as the
[discovery loop](interview-situation-loop.md) decided; the CLI only names when
it is due and where to go when questions stop settling anything.
