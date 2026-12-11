Profile: {profile}
Current situation and cited evidence (quotes expanded from the ledger):
{situation}

Current evidence inventory:
{evidence}

Compile this compass as a semantic judgment, not a box-filling exercise. Check every cited evidence ID against its quote and decide whether it belongs under the direction where it is filed. North is origin context, constraints, and goals in play. West is what recurs across separate cases; explicitly mark one-offs. East is counterexamples, opposing pressures, and where the reading stops holding. South is what the person actually did afterwards: concrete actions, choices, and outcomes. Values, self-description, and aspirations are not South evidence. Interview self-report counts for South only when it narrates a concrete action taken.

Move each misplaced evidence ID to its correct direction or drop it if it does not support the finding. Entries flagged `missing_from_current_evidence` are not in the current evidence ledger: drop those IDs or re-ground them in current IDs, never re-cite a flagged ID. Rewrite each direction's findings to describe that direction. Set each direction status to `found`, `none found`, or `needs research`; use `none found` when the search is honest and empty, not to hide unfinished research. Do not invent evidence or quotes.

Assign a grade and explain it in `grade_reason`:
- 3: all four directions are semantically valid, East has real counterexamples or limits, South has at least two concrete observed actions, and evidence spans more than one independent moment.
- 2: South has at least one concrete observed action and at least three directions are semantically valid.
- 1: mostly self-report, aspiration, or misassigned directions, or no observed action.
- 0: no usable evidence.

Create a complete replacement JSON record from `python -m core situation show`, retaining its id as the `supersedes` value. Keep other record fields, replace compass, grade, and grade_reason, then run `python -m core situation add <compiled-record.json>`. Return the new ID, grade, reason, and a concise account of changes.
