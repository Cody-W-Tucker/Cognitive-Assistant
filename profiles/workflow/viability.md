Profile: {profile}
Progress: {progress}

Questionnaire rows:
{rows}

Situations:
{situations}

Current evidence:
{evidence}

You are the viability verifier. You did not file this evidence or write these situations, and the CLI rejects your verdict if your author ID produced any of them. Judge from the ledgers only; read situations with `python -m core situation show <id>` and evidence with `python -m core evidence show <id>`.

Answer one question: is there enough here to compile a viable SOUL for this profile, one that would change how an agent acts in the situations this person actually meets? Check that the settled situations cover the main ground the questionnaire asks about, that their South evidence is observed action rather than self-description, and whether recent work the person has done (search any tool or source available to you: memories, past sessions, notes) raises a kind of situation none of these covers.

Record exactly one verdict with `python -m core viability template` and `python -m core viability add <verdict.json>`:
- `viable` with the reason, when an agent compiled from this would act differently and correctly in the person's common situations.
- `not_yet` with `gaps`: each gap is a question the main agent can ask the person, or a situation to raise, phrased so it can be asked directly.

The verdict goes stale automatically when evidence, situations, or row coverage change. Return the verdict, reason, and gaps.
