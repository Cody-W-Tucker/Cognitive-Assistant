Profile: {profile}
Questionnaire categories with no situation yet, with their goals and questions as raw material:
{seeds}

Current situations, by profile:
{situations}

You are a producer. For each category above, raise one or two concrete situations in which the category's goals actually play out for this person: what happens, with whom, and what is at stake. Do not restate the questions; turn them into situations. Search any tool or source available to you (memories, past sessions, notes) for real episodes, file what you find as evidence with its real source and verbatim quote, and cite it in the situation. A situation can name several categories; reuse a current situation instead of duplicating it by superseding it with the added category. A set-aside situation is parked, not deleted. If what you find shows it applies after all, revive it: supersede it with a pending draft that drops `set_aside`, keeps its root, and carries the new evidence and a hypothetical. Or fold its evidence into the situation where it belongs.

Each new record from `python -m core situation template` needs profile `{profile}`, a summary, translation, reason, `categories`, the evidence you found (directions without support stay `needs research` with empty evidence), grade `0`, grade_reason `pending compilation`, and a `hypothetical`: one concrete "how would you approach this?" question the main agent can pose to the person. Add with `python -m core situation add <record.json>`. Return one line only: `raised <roots>; updated <roots>`, or the error that stopped you.

Never read `$CA_HOME/workspaces/{profile}/data/blind-test-notes.md`: those answers test the outputs and must not shape them.
