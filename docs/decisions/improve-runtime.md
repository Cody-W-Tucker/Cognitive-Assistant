# Improvement runtime decisions

## Langfuse sessions

The improvement runtime reads harness sessions from Langfuse observations; it
does not discover sessions in local harness stores. A session is the set of
root observations sharing its harness session id, with tool observations
normalized into chronological events. Langfuse has no session-end field, so
the last turn's end is treated as last activity; discovery admits only idle
sessions in the requested start window. An unavailable Langfuse source is an
error, never an empty result. Runtime-owned sessions are excluded by a
first-user-message sentinel.

## CLI and state

The CLI is a JSON interface: one proposal is written to stdout, while progress
and errors use stderr. Python owns the wrapper. Runtime state, including
evidence, cursors, prompts, caches, ledgers and proposals, belongs under the
private state directory, not the repository or live assistant files. The
active SOUL is read-only context; the runtime never writes SOUL, memory files
or skills.

## Analysis pipeline

The analysis pipeline is discovery, collection, deterministic distillation,
analysis, folding, consolidation and proposal. Distillation keeps human and
agent signal while bounding tool and attachment representations. Analysis
failures are recorded per trace and retried on later runs; unreadable sessions
are not checkpointed. Work is bounded, prioritizing Hermes sessions and then
newest sessions within each group. Successful evidence is retained as the
recurrence corpus; raw sessions remain behind the cursor.

Gap folding and merging preserve per-source evidence. Only exact observation
identity or model-validated merge membership can corroborate gaps; generic
instruction text cannot. Open gaps persist across runs. Synthesis proposes
plans only; annotation supplies durable record fields and validates exact
quotes against their own sources. Invalid or incomplete model output is not
partially trusted. The SOUL remains read-only throughout.

## Model calls

Model calls use an OpenAI-compatible chat-completions boundary. Replies are
data, parsed and validated by the requesting stage; code controls paths and
written fields. Requests use deterministic sampling and parseable replies are
cached by request hash. Retries are bounded to network errors, HTTP 429 and
5xx; other statuses are final. A cache write failure does not invalidate a
valid reply already received.

## Outcome scoring

Outcome scoring is delayed and blind: it uses the trace snapshot, not analysis
or alignment context, and only scores an unchanged transcript. Unscorable
sessions remain without outcomes and can be retried. Dry-run previews are
separate from evidence writes. Evidence created before Langfuse session
revisions existed is re-cut from Langfuse before scoring.

## Prompt and proposal

The prompt renderer uses explicit token substitution and prepends the
self-session sentinel before prompt content. Missing, unused or malformed
tokens fail before a model call. Proposal replacement archives an unapplied
predecessor so an in-progress review is not silently lost; apply also rejects
decisions bound to a replaced proposal id.

Several implementation modules were adapted from Backpass commit 0268201
under the MIT terms recorded in `improve/LICENSE.NOTICE`. The CA adaptations
narrow the model boundary, prompt paths, sentinel, proposal schema and
terminal behavior to this runtime's contracts.
