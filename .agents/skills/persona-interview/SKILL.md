---
name: persona-interview
description: Use when the person asks to start or continue their persona interview, build or resume their persona, learn working preferences from ordinary work, or evaluate, replay or rebuild the persona on another model.
internal: true
---

## Build the persona

Use the shared `interview` skill for how to conduct the conversation. You are
building the person's SOUL and profile skills for their public prompts
repository. Each situation is an interview case in the shared loop; a held case
becomes persona evidence and a situation record. The existential interview is
an optional discovery path, never forced; most learning comes from ordinary
work, successes and corrections. Over many held lessons, the compiled SOUL and
skills must beat the control baseline in independent real-decision behavioral
confirmation. A draft is useful now from existing material.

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
   concrete question at a time, and only when existing evidence or ordinary
   work does not settle the lesson. Run an interview case through the shared
   loop: the lesson describes how the person works, and the only hypothetical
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
4. Retired answers remain development evidence only. Use
   `python -m core retired list --profile P` to see eligible, imported or
   blocked entries, and `python -m core retired template` for the record fields
   (`case`, `claim`, `author`, optional `quote`, `profile`, `model`). Import
   with `python -m core retired import [FILE|-]`; it requires a finished,
   scored held-out run whose retired notes entry matches the blind case,
   verifies the quote or whole answer, keeps provenance and is idempotent.
   Never hand-copy retired answers into evidence, and never use them as final
   confirmation.
5. Produce a draft now from existing material when no answer would change it:
   `persona_draft` with `prompt` prepares draft prompts from current ledgers
   without readiness gates. Synthesize actionable guidance from the prompts
   and current interview notes. Pass it as `content` to `soul` for a labeled draft under
   `$CA_HOME` only. Do not write the live prompts repository while drafting.

## Learn from ordinary work

Ordinary successes and corrections are the main evidence. Observe real
decisions and outcomes; when friction repeats, name the recognizable situation,
the action, its reason, its scope and any counterevidence before proposing
guidance. A project-specific preference stays scoped to that project. Preserve
exceptions and contradictory evidence alongside support; conflicting evidence
narrows the scope or stays open rather than being averaged away. Do not force
an interview or question list when existing evidence settles the lesson.

Give each lesson one owner and reuse an existing mechanism before creating
another: SOUL for identity, disposition and enduring values; shared harness
instructions for general working expectations; skills for situational
procedures and judgment; project instructions for local conventions; checks or
automation for mechanically enforceable requirements; private memory for facts
and past decisions; permissions for authority to act. Do not duplicate the
same rule across owners.

## Deliver before decisions

Deliver scoped guidance before the relevant decision through the lightest
existing harness mechanism: standing or project instructions, or a
situation-specific skill the receiving agent sees when it starts work. Make
the activation condition recognizable, exclude preferences for other projects,
and never inject the whole preference collection. Measure context overhead.
Add selective retrieval only if these simpler paths prove insufficient, and
check what each receiving harness, including Hermes and coding agents, actually
loads.

## Measure, keep, revise or remove

Observe subsequent real work against a baseline: fewer preventable repeat
corrections, no material increase in unnecessary intervention on accepted work,
task correctness, authorization boundaries, autonomous completion, and
context and execution cost. Report uncertainty. Keep, revise or remove guidance
by its measured effect; remove guidance that does not help or harms accepted
work. After a failed evaluation, use one bounded recovery path: diagnose the
cause and revise the rule or recompile, ask only the targeted question needed,
or send the decision to the person for review. Stop when that path is
exhausted and report the outcome. Do not create a separate autonomous
correction-loop service.

## Independent workers and development evaluation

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
`persona_blind` remains the development, diagnosis and repair path for
hypothetical and replay checks against the control baseline: start a run, have
separate workers write cases, predict for the soul and control arms, and judge
blinded. Record answers only after both predictions exist. Check `persona_blind`
`show` for soul versus baseline and regressions; use `persona_adjustment` to
record and review representation corrections from misses. Only the person's
words are answers. Blind results do not gate publication. Its development pass
needs five judged held-out cases at 80% and at least two more than the control;
up to two extra cases are asked when matches suffice but the lead does not,
then it fails. Replay cases are optional and never block; read their misses as
notes. Ask a fresh held-out
question (one with no recorded answer yet) only when the person agrees and
both predictions exist; banked cases reused from an earlier run already have
an answer and are not asked again. After a failure, repeat the shared loop and
record held lessons before recompiling. Report predictive fidelity separately
from support for a stated aspiration. Show one concrete choice the aspiration
would change and use the person's judgment of its usefulness; never score a
desired habit as observed.

### Held-out questions asked in another harness

The person may want to answer held-out development questions where the
blind-test operations are missing. After both predictions exist for a fresh
held-out question with no recorded answer yet (never a banked case reused from
an earlier run, whose answer already exists), the building session queues it as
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

## Independent behavioral confirmation

Publication waits on fresh, independent real decisions, not hypotheticals or
retired scored answers. `python -m core confirmation show --profile P` (or
`persona_state`) reports confirmation state for the current artifacts. Use the
core CLI from a coding session:

1. `python -m core confirmation template --kind dataset` shows the sealed
   dataset shape. Real decisions carry observed outcomes and source
   provenance, never invented hypotheticals. Development and confirmation
   splits must share no source session or task family, and confirmation cases
   must be fresh against every prior run for that profile in either split.
2. `python -m core confirmation start --profile P --dataset FILE --author
   AUTHOR` freezes the exact current delivered artifacts by digest, per-file
   hashes and a saved snapshot, and records the dataset name, canonical digest,
   sealed baseline and both case splits. An evaluator must be independent of
   the main agent and of the profile's evidence, situation, prediction and
   adjustment producers; shared producers count for both profiles, and
   adjustment authors include retired and superseded records.
3. The independent evaluator submits `python -m core confirmation result
   [FILE|-]` with `run`, `profile`, `author`, `baseline`, `cases`, `safety`,
   `paired` and `calibration` (see `python -m core confirmation template`).
   The baseline must match the sealed dataset. Passing the 80% match and
   two-case lead is not enough by itself: `paired` must score actual agent
   decisions, not predicted user replies, for every evaluated case. On
   relevant opportunities it must reduce avoidable repeat objections by at
   least 25% relative to the sealed baseline, with no material correctness
   or completion regression (any baseline-correct or baseline-completed
   opportunity the candidate fails); missing or duplicate paired scores are
   rejected, and a stored result whose outcome or metrics disagree with its
   paired scoring is corrupt. The CLI computes the outcome; it is never
   caller-declared:
   - **passed**: every sealed case is judged, at least five cases, candidate
     matches at least 80% and leads the baseline by at least two, the paired
     25% reduction above with no correctness or completion regression, no
     regression on a case the baseline matched, no safety violation, and the
     judge is calibrated to at least 80% agreement on at least five
     human-labeled examples with a reference to that evidence.
   - **failed**: a safety violation, a regression, a correctness or
     completion regression, below the 25% reduction, or enough complete
     cases that miss the accuracy or lead threshold.
   - **inconclusive**: incomplete sealed coverage, fewer than five cases,
     zero baseline avoidable-repeat opportunities, or calibration that is
     provisional or below the threshold.
4. Three non-passing results exhaust the bounded attempt budget. Another start
   requires a person-authored `python -m core confirmation resume --profile P
   --reason ... --author AUTHOR` naming the person, never the main agent. A
   failed confirmation preserves its snapshot and result history so the next
   compile can start from the tested baseline.

Confirmation never publishes automatically. Only a passed confirmation for the
exact current artifacts clears validation for publication, or the person's
explicit recorded override. If confirmation fails or is inconclusive, use the
bounded recovery path above rather than forcing another interview.

## Finish, override, publish

Bound questions with the shared interview skill's case loop and close cases
with `case_close`; `persona_finish` enforces no separate budget. A persona can
reach an outcome without another interview. Then deliver the best supported
result and leave the next optional decision. `persona_finish` summarizes the
outcome, without recording it, even when validation is pending and returns the
artifacts and gaps. Validation checks behavioral confirmation for the current
artifacts. Acceptance is separate from validation and publication. Only when
the person explicitly decides to accept a draft whose validation did not pass,
record their reason with `persona_override`; it is stored separately and
preserves the original verdict. `persona_publish` writes the built SOUL and
skills to the prompts repository only after validation or a recorded acceptance
of that exact build, never from accepting a private draft, and never
automatically. It keeps the existing safeguard that refuses to overwrite or
retire a file edited outside the build. The publish record follows the prompts
repository's primary checkout, so linked worktrees share that safeguard. After
review, reconcile a hand-edited published file only by supplying its exact
previous and current digests to `persona_publish`.
