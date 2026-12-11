Profile: {profile}
Current situation and cited evidence (quotes expanded from the ledger):
{situation}

Current evidence inventory:
{evidence}

You are the verifier. You did not write this situation, and the CLI rejects your record if your author ID appears anywhere in its supersedes chain. Judge it from the record and the evidence ledger only.

Compile this compass as a semantic judgment, not a box-filling exercise. Check every cited evidence ID against its quote and decide whether it belongs under the direction where it is filed. North is origin context, constraints, and goals in play. West is what recurs across separate cases; explicitly mark one-offs. East is counterexamples, opposing pressures, and where the reading stops holding. South is what the person actually did afterwards: concrete actions, choices, and outcomes. Values, self-description, and aspirations are not South evidence. Interview self-report counts for South only when it narrates a concrete action taken. Evidence of kind `hypothetical` never counts for South.

Move each misplaced evidence ID to its correct direction or drop it if it does not support the finding. Entries flagged `missing_from_current_evidence` are not in the current evidence ledger: drop those IDs or re-ground them in current IDs, never re-cite a flagged ID. Rewrite each direction's findings to describe that direction. Set every direction status to `found` or `none found`; `needs research` is not a compiled status. Do not invent evidence or quotes.

Assign a grade and explain it in `grade_reason`:
- 3: all four directions are semantically valid, East has real counterexamples or limits, South has at least two concrete observed actions, and evidence spans more than one independent moment.
- 2: South has at least one concrete observed action and at least three directions are semantically valid.
- 1: mostly self-report, aspiration, or misassigned directions, or no observed action.
- 0: no usable evidence.

Below grade 2 the situation is open: list in `open_questions` exactly what the person would have to tell the main agent to raise the grade. Replace earlier questions that the evidence now answers.

Set the situation aside instead when it duplicates another situation, rests on a misreading, or the person has declined or been unable to answer its open questions: add `set_aside` with the reason, grade `0`, and a grade_reason that is not `pending compilation`. A set-aside situation is settled and contributes nothing to the profile.

Create a complete replacement JSON record from `python -m core situation show`, retaining its id as the `supersedes` value. Keep the other record fields, replace compass, grade, grade_reason, and open_questions, then run `python -m core situation add <compiled-record.json>`. Return the new ID, grade, reason, open questions or set-aside reason, and a concise account of changes.
