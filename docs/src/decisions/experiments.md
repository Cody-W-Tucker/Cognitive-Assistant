# Experiments from what a person notices

## Decision

A person says what bothers them about working with agents. The `experiment`
skill looks for the pattern in Langfuse, agrees one change with them, and
compares how often the pattern occurs before and after.

Langfuse stays the only store of traces. The record of an experiment holds the
question, the pattern, the change and the counts, and lives in the person's
prompts repository. It never holds transcript text.

The tool makes no model calls. It counts a pattern in the exchange of one
answer and the reply to it, within one project when asked, and compares rates
by their 95% ranges. An exchange counts as after the change only if the answer
ran with the changed prompt version, when that prompt is tagged.

The session that opened an experiment cannot judge it, and no verdict other
than inconclusive is accepted before the agreed number of exchanges.

## Why

An earlier runtime here read traces, proposed changes and scored outcomes on
its own in about 3,000 lines, and carried more weight than it lifted. The
harness agent already reads, reasons and edits. What it lacked was an honest
count and a delayed judgment.

Counting by project comes first because a fix can land where the trouble is
rare. The first pattern measured was the person approving a merge: 1.8% of
exchanges in the project that had received the fix, and 5.8% in one that had
not.

## 2026-12-17 follow-up

The [System map](../../../STRATEGY.md) now frames Langfuse as the native system
of record and leaves downstream projects free to bring other trace or
evaluation sources. The decision above scoped this repository's experiment
tooling; it does not forbid those downstream sources.

## 2026-12-23 follow-up

Each experiment also syncs to a Langfuse dataset named `experiments/<id>`,
so Langfuse is a visible dashboard for the expected, before, and actual
outcomes. The record still lives in the person's prompts repository and
holds no transcript text; the dataset metadata carries the same counts
and verdict, not transcripts.

## 2026-12-23 follow-up: experiment sync in Langfuse

Superseded: sync now posts a v4 OTLP experiment span with a `hit_rate`
score instead of a dataset item.
Experiments appear in the Langfuse Experiments tab, so Langfuse stays a
visible dashboard for the expected, before, and actual outcomes.
The span output carries the same counts and verdict, not transcripts.
