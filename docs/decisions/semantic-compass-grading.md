# Semantic compass compilation

Decided 2026-12-10.

## Decision

Compass construction and grading belong to a harness-dispatched subagent. The
CLI validates the ledger and evidence links, preserves append-only revisions,
tracks supersedes and stale evidence, and prints workflow prompts. It does not
decide direction fit or grade by counting evidence IDs.

## Why

The person said:

> "I want a sub agent to compile the compass instead of a script. It's not
> enough that there are 4 directions of content. It has to be semantically
> constructed into the compass. Cli provides prompts to the subagents, not
> perform logic."

The same amount of evidence can represent misplaced content. Semantic
validation therefore belongs in the compiler prompt, with the grade and its
reason recorded in the append-only situation ledger.
