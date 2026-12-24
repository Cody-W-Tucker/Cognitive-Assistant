# Interview and situation discovery loop

> Superseded in part by [bounded discovery](bounded-discovery.md): `next` now calls for independent readiness review instead of leaving the viability decision to the main agent. See [Situations and Compass](../persona/situations-and-compass.md) for the current loop.

Decided 2026-12-11. Supersedes [interview row coverage](interview-row-coverage.md).

## Decision

A situation is the compass plus a prediction. The questionnaire's categories
seed situations; the interview does not track which question an answer
covered. Each situation carries the categories it touches and a hypothetical:
a concrete "how would you approach this?" question for the person.

The interview runs one to one between the main agent and the person. Each
turn the main agent picks a hypothetical situation, dispatches a predictor
subagent in the background, and poses the hypothetical. The predictor never
sees the answer. The main agent appends the answer under a heading naming the
situation and dispatches an evidence subagent in the background while it poses
the next hypothetical. The evidence subagent splits the answer into atomic
evidence, extends it from memories, past sessions, and any other source it can
search, places each line in the right direction of every situation it applies
to, and raises new situations when the answer points somewhere uncovered.

A comparer subagent compares each prediction with the answer and records whether it
was directionally true, with what it taught (moved from the main agent by
[parallel interview turns](parallel-interview.md)). The prediction is not shown to the
person. A separate compiler verifies each compass. A situation is settled when
its compass is at grade 2 or higher and its latest prediction of its current hypothetical matched. A
person's account of how they would approach a situation can support South.

The main agent decides when the read is good enough and dispatches a viability
verifier, which tests the settled situations against what is known about the
person. Compile requires a current `viable` verdict; the verdict goes stale
when evidence, situations, or predictions change.

Producers, predictors, and verifiers are separate subagents. Every evidence,
situation-compass, and situation-predict card issues a fresh author ID. The
CLI rejects a compiled or set-aside situation whose author appears in its
supersedes chain, filed evidence it cites, or predicted it; a prediction from the main agent, and a viability verdict
whose author produced the profile's evidence, situations, or predictions.
The CLI holds the structure and the loop: ledgers, states, author separation,
and the order of cards. Subagents have the freedom inside it: what situations
an answer points to, where evidence belongs, which set-aside situation to
revive or fold into another, and what to ask next. Setting a situation aside
parks it; it is never deleted.

There is no backward compatibility before 1.0: situations without categories
or a hypothetical are recompiled, and the person may restart the interview.
From 1.0 on, ledger format changes ship with a migration that records how
the old format was produced and updates it.

## Why

The person said:

> "I don't want to force us to say which question did the person answer,
> because that just makes us have to answer all of these questions and that
> really drug on... We're streamlining it to operate in that progressive
> discovery way, using the groups of questions as a seed for potential
> situations."

> "if we can predict how the person will respond to the hypothetical, then we
> have a good enough read to possibly make the soul."

> "Settled means that the prediction was directionally true. We have a valid
> compass to help move forward with the different directions and viability. I
> actually think the main agent needs to decide if we are viable at any point
> and then kick off the viability subagent to verify."

> "the evidence lines get extended by the context that the subagent can search
> through. That's the real unlock here is that it's not just my answers."
