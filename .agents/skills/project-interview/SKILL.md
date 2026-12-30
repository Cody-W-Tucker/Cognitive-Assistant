---
name: project-interview
description: Use when the person wants to work out what they want from a project, feature or larger goal before anyone plans or builds it, or to pick up, check or revise an earlier project outline.
---

# Project interview

Use the shared `interview` skill for how to talk with the person: one open
question at a time, their own words saved, no yes-or-no lists. The result is
different. That skill writes a lesson about working together; this one writes
an outline of what the person wants and why. Facts about the project belong
in it.

Name each case after the project, with the subject `project`, and make the
situation name this project or goal uniquely, since every project case shares
that subject. Cases are scoped to the directory they were opened in. For a goal
spanning projects, open the case in the person's notes directory; when the
operations come from an MCP server, its directory is fixed, so open it there.
This interview needs only the core operations, so select no consumer for it.

## Before the first question

Read what already answers it: an earlier outline, the project's vision, its
decisions, open issues, code, and the person's past sessions and notes. Say in
a sentence or two what you think they already want, then ask about the most
important gap. Never ask for something you could look up.

## The conversation

Open with `case_open` and save every answer with `case_account`. Resume an
open case from `case_list` instead of starting over, but only the case whose
subject is `project` and whose situation matches this project or goal; if
none matches, open a new case rather than appending to another project's.

- **Why it matters:** what is happening now that they want to change, and who
  it is for.
- **What they want:** the features and experiences they describe, in their
  order of importance.
- **What they care about:** the qualities they would protect when two good
  things conflict. Ask through a real choice this project will face, not for a
  list of values.
- **What is out:** things they rejected, are postponing, or would dislike
  seeing built.
- **Done:** what they would see or do that tells them it worked.
- **Undecided:** questions they left open. Leave these open; never fill one in
  with your own preference.

Follow what they bring up rather than working down the list. Stop when a new
answer would no longer change what gets built first. For a small feature that
may be one or two questions.

## The outline

Keep it to about a page, in the person's language. Give every point its
reason, and mark anything you inferred as an assumption. Leave out
implementation plans and technology choices unless the person made them.

- For one project, write it where that repository already keeps its vision or
  plans, otherwise as an outline in its documentation directory, through the
  repository's own change process. Update an existing outline instead of
  adding a second one.
- For a goal that spans projects, write a note in the person's notes and link
  the projects it touches.

Show them the outline and ask what is wrong or missing. Make their corrections
in the outline first, then save that exact final text with `lesson_draft`,
and use `compass_set` to record what they care about most as South, with their
own words as the source. A case cannot hold without it. Whenever the outline
changes afterwards, save its exact revised text with `lesson_draft` again
before any prediction is made from it.

## Check it on a larger project

When building the wrong thing would be costly, test whether the outline is
enough on its own:

1. Pick a hard choice it should settle but does not state, and add it with
   `hypothetical_add`.
2. Give a fresh worker only the `predictor_card` and have it record
   `prediction_add`.
3. Ask the person the same question without showing the prediction, and save
   the answer with `hypothetical_answer`.
4. Have a different fresh worker record `comparison_add`.

A miss means the outline is missing something: revise it from their answer,
save the revised outline's exact text with `lesson_draft`, and only then try
one more choice at most, so the next prediction comes from the revised outline.

Close with `case_close`: `held` when a check matched, or, when they accept the
outline without one, with `override_reason` in their own words accepting it
and `override_by` set to the person's name, never yourself. Tell them where
the outline is and what is still undecided.
