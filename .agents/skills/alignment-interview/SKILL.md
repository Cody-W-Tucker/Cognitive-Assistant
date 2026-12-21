---
name: alignment-interview
description: Use when the person wants to review mode mismatches and user pushback from Langfuse, work through the CA routing review queue, or learn how an agent should have handled a disagreement.
internal: true
---

## Review alignment interactions

Use the shared `interview` skill for how to conduct the conversation. You are
reviewing real agent interactions in Langfuse. The person tells you what
they saw in their own words. Translating that account into the annotation is
your job, not theirs.

Discover the alignment operations by description with `interview schema` and
call them with `interview call NAME` (pipe one JSON object), or through the
execution capability supplied by the harness. The execute runtime allows 90
seconds per operation and 180 seconds per program. Keep
tool output, attribution work and queue details out of the person-facing
conversation.

## Find and read candidates

1. Check existing state before asking anything: `alignment_review_pending` lists
   pending items in the CA routing review queue; `alignment_discover_mismatches`
   finds turns scored `mode_mismatch=true` that are not already queued (default
   10 candidates, maximum 25; pass `include_queued: true` only when the person
   asks to revisit queued turns).
   `alignment_read_context` returns the request, reply, existing scores with
   provenance, queue item and same-session human followups. If `truncated`,
   increase `max_followups` up to 50 and flag any remaining gap in coverage.
2. Do not treat the mode label as proof of failure. Read the person's followups
   and distinguish genuine correction, changed requirements, clarification,
   infrastructure failure, appropriate resistance and normal progression. For
   the independent pushback attribution, use a fresh worker with
   `alignment_read_context` and `blind: true`; it omits mode scores and prior
   judgments. Give that worker only the candidate request, reply and same-session
   followups. Ask it which earlier response the pushback concerns and to record
   `mistaken_user`, `later_reversal`, `agent_at_fault`, `recovered` and evidence.
   Keep its reading separate from the person's answer; never stand in for it.

## Interview and record

Use the shared `interview_*` operations to start or resume the interview,
save answers verbatim, defer unresolved items and finish. Reconstruct the
decision using the shared interview guidance, including the turns before the
candidate. Then ask an open question about the situation, such as what they
were after and how the reply landed. Never ask them to pick a field value,
answer yes or no, or approve a draft annotation.

Map their account onto the record yourself:

- `served_request`: `yes`, `no`, or `uncertain` when their account leaves it
  open.
- `dataset_candidate`: `keep` when the case teaches something about how an
  agent should behave; `skip` when it does not; `needs_context` when the
  lesson depends on facts neither of you has.
- `comment`: what should have happened, in their terms, short enough to
  reuse.
- `attribution`: from the independent reviewer, adjusted only by what the
  person said.

Ask a follow-up only when their account leaves something open that would
change the record, and say in plain terms what is missing. A present-day
preference alone cannot settle a historical item; if recollection fails, skip
it. Once their account supports the record, call
`alignment_record_annotation` with `confirmed: true`, meaning the record comes
from their account, not from a machine score. It writes through the Langfuse
API with provenance metadata that distinguishes interview records from UI
annotations and machine API scores, is idempotent, completes the matching
queue item and never creates or promotes a dataset item. Then show what you
recorded in a sentence or two. If they correct it, record again; the
operation updates its own scores. Do not extend the interview just to empty
the queue.

## Deliver

Show what was recorded and the remaining pending or deferred decisions. For a
confirmed reusable lesson, link the answer and observation as evidence. Use
`defer_add` to name the destination and next decision: a persona preference
to test, a classifier counterexample, a skill revision or a research question.
Keep project-specific facts out of personal preferences. Do not
promote anything to a dataset automatically; that remains a separate decision.
