# Interview and situation discovery loop

Decided 2026-12-11.

## Decision

The interview runs one to one between the main agent and the person. After
each answer the main agent dispatches an evidence subagent in the background
and asks the next question. The evidence subagent files the evidence and the
questionnaire rows covered, searches available sources for context, and links
the evidence to the situations it applies to, raising new ones as hypothetical
drafts with open questions for the person. The main agent uses those
situations and questions to ask questions that cover more per turn.

Producers and verifiers are separate subagents. Every subagent card issues a
fresh author ID. The CLI rejects a compiled or set-aside situation whose author
appears in its supersedes chain, and a viability verdict whose author produced
the profile's evidence or situations. Compiled situations below grade 2 must
list open questions, or the verifier sets them aside, so every situation has a
next step that ends.

The persona is ready to compile when every row is covered, every situation is
settled or set aside, and a current viability verdict says `viable`. The CLI
fingerprints the verdict's inputs and treats it as stale when they change.
`compile prepare` requires the verdict, and there is no grandfathering: an
earlier compile run does not satisfy the gate.

This replaces the per-direction research cards; the evidence subagent searches
for context as it raises situations. The situations gate decision from
`semantic-compass-grading.md` still holds for grading; unlinked evidence stays
informational.

## Why

The person said:

> "after an answer, the subagent one is dispatched to file away that evidence
> the person just said and while the main agent asks the next question. When a
> subagent returns it will tell which situations that evidence applies to it
> will need to create those situations hypothetically based on the evidence and
> the context that it searched and found"

> "it is in fact finished once all of the hypotheticals are settled, all the
> compasses are right and we have enough evidence, then we can build a
> different outputs."

> "The subagent that proposes the situation cannot verify it."
