---
name: interview
description: Turn a situation into a lasting lesson about how agents should work with the person, test only where it stops applying, and write it where it will be used. Use for project or design interviews, or alongside a specialized interview skill.
---

# Interview

An interview turns one situation into a lasting lesson about how agents and
the person work together, and writes it where the long-term system will use
it. Most situations deserve a lesson and no questions at all. Spend the
person's attention only on where a lesson stops applying.

Name the destination first: a Langfuse correction, persona evidence, an
instructions file. Use the matching consumer skill or the project's
`.interviews/<subject>.md`. Downstream projects with their own brand or other
interview-like skills use this interview method and plugin.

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
3. **Lesson.** Write the lesson with `lesson_draft` at the level of the working
   relationship, not the case's topic. "Verify a stated fact before removing a
   safeguard and name the trade-off in one sentence" is a lesson; "keep lint in
   the flake check" is a fact about one repository. Save facts like that to the
   harness's memory instead.
4. **Fill the compass** with `compass_set`, from evidence you already have
   before asking anything:
   - **North:** the original context and goal, from your reconstruction.
   - **South:** how the person acts or says they would, from their account.
   - **West:** the same pattern in separate cases. Search their other
     sessions and notes. Record `none found` honestly when there is none.
   - **East:** where the lesson stops. Every lesson overcorrects somewhere:
     "challenge me when I'm wrong" becomes nagging. If their history already
     shows a real limit, record it as found and skip the hypothetical.
     Otherwise add one hypothetical on that opposite edge with
     `hypothetical_add`, preferably from a different domain. Never vary the
     case's own topic or invent constraints that force a workaround.
5. **Predict blind.** Give a fresh worker only the `predictor_card` and have it
   record `prediction_add`. Never predict yourself.
6. **Ask.** Show the person the hypothetical, not the prediction. Save their
   words with `hypothetical_answer`.
7. **Compare.** A different fresh worker records `comparison_add`. A match
   covers East. The case holds once South is found and East is covered;
   `case_get` shows the compass and verdict. Stop there. On a miss, rewrite
   the lesson's limit from their answer and try one more edge at most.
8. **Close.** Write the lesson to its destination and close with
   `case_close`. If the person says the case isn't worth more time, close it
   at once: `held` with their words as the override reason if their account
   already settled the lesson, otherwise `abandoned`.

When the person's account or history already shows where the limit is,
record it as East and skip the hypothetical. When a prediction already
worked in the original situation, that is the evidence; don't re-prove it.

Ask one thing at a time. If the person challenges a hypothetical's premise,
answer the challenge; that reply is not their answer. A reworded situation is
a new hypothetical with its own blind prediction. If you think a judge
misread an answer, say so and revise the lesson; never record a comparison
yourself. Never spend a turn restating what they said.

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
