---
name: alignment-interview
description: Use when the person wants to learn from past agent interactions in Langfuse, work through the CA routing review queue or mode mismatches, or point at a conversation and ask what it reveals about how they work or how agents should route.
internal: true
---

## Learn from real interactions

Use the shared `interview` skill for how to conduct the conversation. The
queue is a source of learning, not a list to clear. Look for interactions
that could change something lasting:

- **Person learning:** the person acted on an incomplete picture of how a
  system works. Example: they asked to delete a cache to fix slow builds, the
  cache was what made the builds fast, and they later restored it. The agent
  complied instead of explaining the trade-off.
- **Routing gap:** the agent chose the wrong kind of help, and a rule,
  skill or context change would make the right choice likely next time.
- **Working preference:** a long-standing way the person wants to work,
  visible across several situations. This is the most valuable finding.

Judge everything else yourself. Ask the person only about cases where their
view could change a rule, a skill, the SOUL or their own understanding.

Discover operations by description with `interview schema` and `interview
call NAME`, or through the execution capability the harness supplies. The
execute runtime allows 90 seconds per operation and 180 per program. Keep
tool output, queue details and worker reasoning out of the conversation.

## Triage before asking

1. Read candidates from `alignment_review_pending`,
   `alignment_discover_mismatches` (default 10, maximum 25) or an observation
   or conversation the person names. Use `alignment_read_context` for the
   request, reply, scores and same-session follow-ups. If `truncated`, raise
   `max_followups` up to 50.
2. Follow each case beyond its session. Search the person's past sessions
   and notes through whatever the harness provides for later reversals,
   repeats of the same correction, and related decisions. Repeats are the
   compass's West and reversals or exceptions its East; a pattern across
   sessions is stronger than a single exchange.
3. Get an independent reading of any pushback from a fresh worker using
   `alignment_read_context` with `blind: true`. Give it only the request,
   reply and follow-ups. Do not stand in for it.
4. Score each case's learning value from 0 to 100. Use 100 for a durable
   working preference, high values for a clear routing gap or person
   learning, and low values for a correct reply, an infrastructure failure, a
   blocked tool or ordinary progress. Do not treat a mode mismatch as a
   failure.
5. Record low-value cases yourself with `alignment_record_annotation`,
   `reviewer: "agent"` and a `learning` object with kind, value and reason.
   This is labeled as your judgment, never the person's. Do not raise these
   cases with the person.

## Run the loop on what matters

Bring at most one or two high-value cases per session, strongest first, and
run each through the shared interview loop with subject `alignment` and
source `langfuse:observation/<id>`. Reconstruct the decision as the shared
guidance describes, say briefly what you think the case reveals, and ask the
one open question that would change the lesson. For example: "Were the builds
slow for another reason, or did you not yet know the cache was what made
them fast?"

Write the lesson as the way an agent should work with the person, not as a
fact about the case's topic, and save topic facts to the harness's memory. If
their account doesn't already show where the lesson stops, test its opposite
edge once, as the shared loop describes, then stop.

Then record the result with `alignment_record_correction`, `case_id`,
`reviewer: "person"` and `confirmed: true`. The lesson and whether it holds
come from the case. Supply:

- `corrected_output`: what the agent should have replied, written so another
  system can use it as the expected output for that turn. Keep it to the reply,
  not commentary about it.
- `served_request`, `dataset_candidate`, a short reusable `comment`, the
  worker's `attribution` adjusted by what the person said, and `learning`.

If the case closed on budget, record it only if the person decides to keep
the unfinished lesson, with `accepted_without_holding: true`. The operation is
idempotent, replaces your earlier agent record for the same turn, completes
the queue item and never promotes a dataset item. Say in a sentence what you
recorded and whether it holds. If they can't recall the situation, skip it.

## Carry the learning forward

The correction is the entry point; the lesson is the output. Name what
changes:

- **Person learning:** explain the concept in two or three sentences,
  grounded in their own system, and save it to the harness's memory.
- **Routing gap:** propose the specific rule, skill or context change, on a
  branch of the repository that owns it.
- **Working preference:** record it as persona evidence when the persona
  consumer is enabled; otherwise name it in your closing message as persona
  material.

Keep project facts out of personal preferences. Report how many cases you
judged yourself and how many remain.
