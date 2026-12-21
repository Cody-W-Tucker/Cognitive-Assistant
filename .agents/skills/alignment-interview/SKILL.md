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
   repeats of the same correction, and related decisions. A pattern across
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

## Interview about what matters

Bring at most one or two high-value cases per session, strongest first.
Start or resume the interview record with `interview_start` before your first
question, record each question with `interview_ask` and save each answer with
`interview_answer` as soon as it arrives.
Reconstruct the decision as the shared guidance describes: the goal, what
they understood then, the exchange, and what happened later, including other
sessions. Then say what you think the case reveals and ask the one question
whose answer would change what happens next. For example: "Were the builds
slow for another reason, or did you not yet know the cache was what made them
fast? If the second, I'd want agents to explain the trade-off before deleting
something you ask them to delete." Never ask them to restate the
exchange, pick a field value, answer yes or no or approve a draft.

Turn their account into the record yourself: `served_request`,
`dataset_candidate`, a reusable `comment` on what should have happened,
`attribution` from the worker adjusted by what they said, and `learning`.
Record with `reviewer: "person"` and `confirmed: true`, then say in a
sentence what you recorded. A person record replaces your earlier agent
record for the same turn. The operation is idempotent, completes the queue
item and never promotes a dataset item. If they can't recall the situation,
skip it.

## Carry the learning forward

The annotation is the entry point; the lesson is the output. Name what
changes:

- **Person learning:** explain the concept in two or three sentences,
  grounded in their own system, and note it for future context.
- **Routing gap:** propose the specific rule, skill or context change.
- **Working preference:** record it as persona evidence when the persona
  consumer is enabled, otherwise with `defer_add` naming the persona as its
  destination.

Use `defer_add` for anything that needs a later decision, with its
destination. Keep project facts out of personal preferences. Report how
many cases you judged yourself and how many remain.
