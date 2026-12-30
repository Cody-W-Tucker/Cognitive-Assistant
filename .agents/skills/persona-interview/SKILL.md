---
name: persona-interview
description: Use when the person asks to start or continue their persona interview, build or resume their persona, or replay or rebuild it on another model.
internal: true
---

## Build the persona

Use the shared `interview` skill for how to conduct the conversation. You are
building the person's SOUL and profile skills for their public prompts
repository. Each situation is an interview case in the shared loop; a held case
becomes persona evidence and a situation record. Over many held lessons, the
compiled SOUL and skills must beat the control baseline in the blind test. A
draft is useful now from existing material.

Discover the persona operations by description through the supplied execution
capability or with `interview schema` and `interview call NAME` (pipe one JSON
object). Keep tool output and worker work out of the person-facing conversation.

Some harnesses reach these operations through an MCP server's `search` and
`call` tools, without the ones that build, test or publish and without access to
files under `$CA_HOME`. There, run the interview and record held lessons, then
tell the person that building continues in a coding session in their prompts
repository.

## Work from the evidence

1. Check existing state with `persona_state` and read the relevant questionnaires
   with `persona_seeds`; resume matching work instead of repeating questions.
   Pick the next situation from unseeded categories, evidence gaps, or open
   situations in `persona_state`. Never edit interview notes by hand.
2. Reconstruct historical decisions as in the shared interview guidance.
   Distinguish a preference expressed today from a remembered decision. Ask one
   concrete question at a time. Run each situation through the shared loop:
   the lesson describes how the person works, and the only hypothetical
   tests where that lesson stops applying. Fill the compass with
   `compass_set`, and stop once the case holds: South found and East
   covered by real evidence or a matched blind prediction. Never
   predict yourself or show the prediction to the person.
3. When a case holds, or the person explicitly overrides a non-holding case and
   you close it `held` with `override_reason` and `override_by`, call
   `persona_record_lesson` with its `case_id`, profile, optional `roots` and
   `categories`, and `author`. It appends the verbatim account and each answered
   hypothetical to the shared interview notes, creates quote-checked evidence
   citing those note ranges, and adds one pending situation carrying the held
   lesson. Rerunning it returns the existing records. Use `persona_evidence` and
   `persona_situation` only for manual ledger maintenance or compass compilation.
   Keep observed habits separate from explicitly desired changes. When they
   diverge, show what the person usually does and how they want the agent to
   help them grow. Never copy pending or unretired held-out answers into
   evidence, notes or predictor context. Finished scored retired answers may
   be imported explicitly through `python -m core retired import` after they
   are retired into interview notes (see
   `docs/decisions/retired-answer-reuse.md`).
4. Produce a draft now from existing material when no answer would change it:
   `persona_draft` with `prompt` prepares draft prompts from current ledgers
   without readiness gates. Synthesize actionable guidance from the prompts
   and current interview notes. Pass it as `content` to `soul` for a labeled draft under
   `$CA_HOME` only. Do not write the live prompts repository while drafting.

## Independent workers and blind improvement

Choose the work that matters for this decision. Use `persona_worker` to
inspect existing cards and issue only the missing work. Claim each card
yourself and keep its token; hand the returned claimed body to a fresh
subagent. Release a stopped card with that token only after confirming its
subagent stopped; an unreleased claim recovers as stale after 30 minutes.
Each worker uses its own author ID and writes through the CLI; never reuse a
subagent across cards or stand in for an independent predictor, verifier or
judge. Give a worker only its claimed body and allowed inputs, never the
producer's reasoning.

`persona_compile` prepares and synthesizes profiles once viable. Have
independent compass-compile workers grade pending situations before viability.
`persona_blind` runs the blinded predictive test against the control baseline
over the collected held lessons: start a run, have separate workers write
cases, predict for the soul and control arms, and judge blinded. Record
held-out answers only after both predictions exist. Check `persona_blind`
`show` for soul versus baseline and regressions; use `persona_adjustment` to
record and review representation corrections from misses. Only held-out cases
decide the test, and only the person's words are answers. It passes with five
judged held-out cases when the soul matches at least 80% and at least two more
than the control. Replay cases are optional and never block; read their misses
as notes. Ask fresh held-out questions (ones with no recorded answer yet) as
soon as both predictions exist; banked cases reused from an earlier run already
have an answer and are not asked again. After a
failure, repeat the shared loop and record held lessons before recompiling. Report predictive fidelity separately from support
for a stated aspiration. Show one concrete choice the aspiration would change
and use the person's judgment of its usefulness; never score a desired habit as
observed.

### Held-out questions asked in another harness

The person may want to answer held-out questions where the blind-test
operations are missing. After both predictions exist for a fresh held-out
question with no recorded answer yet (never a banked case reused from an
earlier run, whose answer already exists), the building session queues it as
a case with the subject `blind-test`, the source `blind:<case id>` and the
exact question as its situation. Cases are scoped to the directory they were
opened in, and the chat agent reaches the interview over MCP, whose directory
is fixed, so queue the case in that directory. Before queueing, check
`case_list` there for an open case with the same source and do not queue a
second one for the same blind case. Nothing about a prediction goes in the
case.

Whoever asks takes the open `blind-test` cases that have no account, one at a
time. Ask the question as written, without hints, examples, your own view or a
probing follow-up. If the person asks what it means, clarify the wording only.
Save their whole answer verbatim with one `case_account`. Skip the rest of the
loop: no lesson, compass, hypothetical or prediction, and leave the case open.
Say how many are left, and that scoring happens in a coding session.

In that same MCP directory, the building session reads each answer back,
records it verbatim with `persona_blind` `answer`, then closes the case as
`abandoned`, because it never held a lesson.

## Finish, override, publish

Bound questions with the shared interview skill's case loop and close cases
with `case_close`; `persona_finish` enforces no separate budget. Then deliver
the best supported result and leave the next optional decision.
`persona_finish` summarizes the outcome, without recording it, even when
validation is pending and returns the artifacts and gaps. Acceptance is
separate from validation and publication. Only when the person explicitly
decides to accept a draft whose validation did not pass, record their reason
with `persona_override`; it is stored separately and preserves the original
verdict. `persona_publish` writes the built SOUL and skills to the prompts
repository only after validation or a recorded acceptance of that exact build,
never from accepting a private draft. It keeps the existing safeguard that
refuses to overwrite a file edited outside the build.
