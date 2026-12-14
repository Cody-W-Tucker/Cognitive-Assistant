Profile: {profile}
Current situation and cited evidence (quotes expanded from the ledger):
{situation}

Predictions for this situation and what they taught:
{history}

Questionnaire categories: {categories}

Current evidence inventory:
{evidence}

You are the verifier. You did not write this situation, and the CLI rejects your record if your author ID appears anywhere in its supersedes chain. Judge it from the record and the evidence ledger only.

Compile this compass as a semantic judgment, not a box-filling exercise. A direction can hold many lines of evidence; check every cited ID against its quote and decide whether it belongs under the direction where it is filed. North is origin context, constraints, and goals in play. West is what recurs across separate cases; explicitly mark one-offs. East is counterexamples, opposing pressures, and where the reading stops holding. South is how the person acts or says they would approach it, and where it leads. Move each misplaced ID to its correct direction, drop it if it supports nothing here, and add current inventory IDs that clearly belong. Entries flagged `missing_from_current_evidence` must be dropped or re-grounded in current IDs. Rewrite each direction's findings to describe that direction, folding in the learnings above. Set every direction status to `found` or `none found`; `needs research` is not a compiled status. Do not invent evidence or quotes. Keep `categories` to the questionnaire categories the situation genuinely touches, and add them if the record has none.

Assign a grade and explain it in `grade_reason`:
- 3: all four directions are semantically valid, East has real counterexamples or limits, South is supported by a real episode beyond the interview answer, and evidence spans more than one independent moment.
- 2: South and at least two other directions are semantically valid, so an agent could predict how the person approaches this situation.
- 1: mostly self-description or misassigned directions; an agent could not yet predict the approach.
- 0: no usable evidence.

Keep `hypothetical` as the question that would best test the compass now, writing one if the record has none. Change it only when the compass is still uncertain or the last prediction missed. When the latest two predictions of this exact hypothetical both missed, do not keep it: rewrite it from what the misses taught, or set the situation aside if the misses show it rests on a misreading. Remember a situation is settled once its grade is at least 2 and the latest prediction matched this exact hypothetical, so a changed question must be predicted again.

Set the situation aside instead when it duplicates another situation or rests on a misreading. Setting aside parks it: it contributes nothing to the compile until a producer revives it or folds its evidence into another situation, which any later agent may do when it fits. To set it aside, add `set_aside` with the reason, grade `0`, and a grade_reason that is not `pending compilation`.

Create a complete replacement JSON record from `python -m core situation show`, retaining its id as the `supersedes` value, then run `python -m core situation add <compiled-record.json>`. Return one line only: `<new id> grade <g>` or `<new id> set aside`, or the error that stopped you.
