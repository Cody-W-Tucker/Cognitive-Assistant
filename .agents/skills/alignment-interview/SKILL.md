---
name: alignment-interview
description: Use when the person wants to review mode mismatches and user pushback from Langfuse, confirm routing annotations for the CA routing review queue, or learn how an agent should have handled a disagreement.
internal: true
---

## Review alignment interactions

Use the shared `interview` skill for how to conduct the conversation. You are
reviewing real agent interactions in Langfuse and recording only annotations
the person has explicitly confirmed.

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

Ask one concrete question at a time and default to at most three questions,
including follow-ups. Reconstruct the decision using the shared interview
guidance, including the turns before the candidate. A present-day preference
alone cannot close a historical queue item. Ask what they meant, what should
have happened, and whether an apparent pushback was mistaken or later reversed.
Use the shared `interview_*` operations to start or resume the interview,
record answers verbatim separately from readings, defer unresolved items and
finish. Do not extend the interview just to empty the queue.

Record only what the person's own answers support. Their answer confirms a
record that only restates it. Ask before recording an inference they have
not stated, such as fault or a verdict they did not give. Then call
`alignment_record_annotation` with `confirmed: true`, the
chosen `served_request` (`yes`, `no` or `uncertain`), `dataset_candidate`
(`keep`, `skip` or `needs_context`), the explanation comment and any confirmed
attribution. It writes through the Langfuse API with provenance metadata that
distinguishes human-confirmed interview answers from UI annotations and machine
API scores, is idempotent, completes the matching queue item and never creates
or promotes a dataset item. If the person does not confirm, leave the
annotation unrecorded or defer the decision.

## Deliver

Show what was recorded and the remaining pending or deferred decisions. For a
confirmed reusable lesson, link the answer and observation as evidence. Use
`defer_add` to name the destination and next decision: a persona preference
to test, a classifier counterexample, a skill revision or a research question.
Keep project-specific facts out of personal preferences. Do not
promote anything to a dataset automatically; that remains a separate decision.
