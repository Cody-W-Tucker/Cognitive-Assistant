---
name: interview
description: Learn how a person thinks about a situation until a lesson predicts their choices, then write it where it will be used. Use for project, brand or design interviews, or alongside a specialized interview skill.
---

# Interview

An interview turns the person's account of a situation into a lesson that
another agent can apply. A lesson is done when an independent worker, given
only the lesson, predicts the person's choice in situations it has not seen.

Name the destination first: a Langfuse correction, persona evidence, a
section of `BRAND.md`, an instructions file. Use the matching consumer skill or
the project's `.interviews/<subject>.md`; for a brand interview without one,
use [the example](brand.md).

Discover operations by description and inspect their input schemas, through
the supplied execution capability or `interview schema` and `interview call
NAME` with one JSON object on stdin. A project selects bundled consumers in
`.interviews/consumers.json`; `CA_INTERVIEW_CONSUMERS` overrides it, and an
empty value selects only the loop. Resume an open case from `case_list`
before opening a new one.

## The loop

1. **Situation.** Pick a case worth the person's time and reconstruct it (see
   below). Open it with `case_open`, naming its source.
2. **Account.** Ask one open question about what they saw and wanted. Save
   their words with `case_account`. Never ask them to restate the exchange,
   pick a field value, answer yes or no or approve a draft.
3. **Lesson.** Write the rule their account implies with `lesson_draft`: what
   an agent should notice and do, in one to three sentences. Don't show it to
   them for approval.
4. **Hypotheticals.** Add situations with `hypothetical_add` that change one
   fact the lesson depends on: where it should apply, where it should not, and
   where the person might bend it. Prefer situations likely to come up again.
5. **Predict blind.** For each hypothetical, give a fresh worker only the
   `predictor_card` and have it record `prediction_add`. Never predict
   yourself, and never pass the account or earlier answers.
6. **Ask.** Show the person the hypothetical, not the prediction. Save their
   words with `hypothetical_answer`.
7. **Compare.** A different fresh worker compares the prediction with the
   answer and records `comparison_add`. On a miss, revise the lesson; earlier
   matches no longer count. On a match, continue.
8. **Hold.** The case holds when the latest predictions from the current
   lesson matched; `case_get` shows the verdict. Then write the result to its
   destination and close with `case_close`. If the hypothetical budget runs
   out first, close it as `budget` and deliver the best lesson, labeled as
   not yet holding. Record `held` without holding only on the person's own
   decision, with their reason.

Ask one thing at a time. If the person challenges a hypothetical's premise,
answer the challenge; that reply is not their answer. If you then reword the
situation, add the reworded version as a new hypothetical with its own blind
prediction, and save their answer against the version they actually answered.
If you think a judge misread an answer, say so and revise the lesson; never
record a comparison yourself. If an answer already settles a hypothetical you
planned, drop it. Never spend a turn restating what they said. Honor skips
and corrections.

## Reconstruct a past decision before asking about it

For any historical example, read back to the original goal and forward to
the outcome, including later sessions when available. Give enough context to
recognize the decision without reopening the source:

- Anchor it in time and project. What were they trying to accomplish?
- Describe what existed, what they knew then and the choice that mattered.
  Explain unfamiliar terms by the job they did.
- Recall the key exchange in their own words and what was actually done.
- Separate what happened later, including reversals, from what was known at
  the time. Flag missing evidence.

For example: "In October you were building a readiness ladder to decide which
jobs the system could take on. Configuration showed what was installed, but
logs could show what had actually run. You asked to preserve that distinction.
The agent documented it and left live monitoring for later. What did you need
the first version to demonstrate?"

If recollection fails, look for the missing detail rather than repeating the
question. Accept a skip. A present-day preference stated in a hypothetical is
present judgment, never evidence of past intent.

## Deliver

Write the lesson to its destination with the consumer's operation, or into the
deliverable file. Tell the person in a sentence or two what you recorded and
whether it holds. Distill; don't recount the attempts. Send anything that
needs a later decision to the place it will be seen: an instructions file on
a branch, the harness's memory, persona evidence or an issue. Keep raw notes
out of public outputs.
