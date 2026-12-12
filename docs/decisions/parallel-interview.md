# Parallel interview turns

> Superseded in part by [bounded discovery](bounded-discovery.md): one question now tests one to four open situations, and `next --wave` returns pending discovery work or falls through to the next gated step instead of always ending with a question card. See the [CLI reference](../CLI-and-Command-Reference.md#next-step) for current behavior.

Decided 2026-12-11. Extends [one interview for every profile](shared-interview.md).

## Decision

One posed question can test two to four open situations across profiles. The
main agent picks a cluster that one concrete scenario can test, composes one
question whose answer speaks to every chosen hypothetical, and runs
`next --predict ROOT ROOT ... --question TEXT`. That prints one predictor card
per root, each with its own author ID; every predictor is dispatched at once in
the background and sees its situation's hypothetical and the posed question,
never the answer. `prediction add` accepts a null `profile` and takes the
profile from the situation. The notes entry's `## ` heading names every root
the question tested.

`next --wave` prints every discovery card that can run in parallel now: an
evidence card for every unfiled entry and one comparison card per answered
entry, covering every unchecked prediction that entry answers. When none of
those are pending, it prints a compass-compile card for every situation
awaiting compile and a seed card per profile with unseeded categories. It
always ends with the main agent's question card, so the main agent dispatches
the wave and poses the next question without waiting. Plain `next` still
prints one card, the first of the wave.

Comparison moves from the main agent to a background comparer subagent
(`situation-compass`) with its own author ID, recorded with
`prediction check ID --author AUTHOR`. The CLI rejects a check by the
prediction's own author. Each prediction is judged separately against the part
of the answer that speaks to its situation, and is `void` when the answer does
not speak to that situation. A comparison no longer waits for its entry to be
filed.

Settlement is unchanged: grade 2 or higher, a complete compass, and the latest
check for the root matched the situation's current hypothetical. One answer
can therefore settle several situations at once.

## Why

The person said:

> "we need to let one answer settle more than one situation ... massively
> parallelize this process so that we hit that 30 minute mark ... so that
> these subagents are worth it."

One question per situation, with filing and comparison waiting on each other,
kept the person's time and the subagents serial. Testing several situations
per question and dispatching every ready card at once spends the person's time
only on answering.
