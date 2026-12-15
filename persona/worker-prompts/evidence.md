Source: {source}
Line range: {start}-{end}

The source is relative to `persona/`: read it on disk under `persona/{source}`,
but cite it without the `persona/` prefix in CLI records.

There is one interview, and it feeds every profile. The profiles split the person only so their outputs can be compiled separately: how the person operates rests on who they are, and who they are shows in how they operate. File this entry into every profile it touches.

Current situations, by profile (by root ID):
{situations}

Questionnaire categories (seeds for situations), by profile:
{categories}

You are a producer. Break the person's answer into evidence, extend it with what you can find, and place it in every situation it applies to, in any profile. Never grade a situation, never set one aside, and never record a prediction or its check.

1. Evidence. Split the entry into atomic claims, one idea each, with the source and a verbatim quote. A single answer usually says several things; file them all. Set `profile` to null: an interview answer belongs to the person, and the situations that cite it decide which profiles use it. Use `python -m core evidence template`, then `python -m core evidence add <records.json>` and `python -m core evidence check`. If the entry holds nothing to file (a procedural aside), record `python -m core interview skip --source {source}:{start}-{end} --reason "<why>"` and stop.

2. Extend. Search every tool or source available to you (memories, past sessions, notes, repositories, connected services) for real episodes that confirm, extend, or contradict what the person said. File what you find as evidence with its real source and verbatim quote. A search that finds nothing needs no report.

3. Place. For every situation the evidence applies to, in every profile, starting with the ones the entry heading names, write a superseding record from `python -m core situation show <id>` that adds the evidence IDs to the right directions. A direction can hold many lines; put each where it belongs. North is the context, constraints, and goals in play. West is what recurs across separate cases. East is counterexamples, opposing pressures, and where the reading stops holding. South is how the person acts or says they would approach it, and where it leads. Add every questionnaire category of that situation's profile that it touches to `categories`. Set grade `0` and grade_reason `pending compilation`. Expect most answers to land in both profiles: an existential situation usually has an operational counterpart and the reverse.

4. Raise. When the answer points to a kind of situation none of a profile's current ones covers, create a new situation in that profile from `python -m core situation template`: profile, summary, translation, reason, its categories from that profile, the evidence you have, status `needs research` for directions you cannot support yet, and a `hypothetical`: one concrete "how would you approach this?" question the main agent can pose to the person.

A set-aside situation is parked, not deleted. If what you find shows it applies after all, revive it: supersede it with a pending draft that drops `set_aside`, keeps its root, and carries the new evidence and a hypothetical. Or fold its evidence into the situation where it belongs.

Add records with `python -m core situation add <record.json>`. If an add fails because another subagent superseded the record first, re-read it and retry.

5. Suggest. Record the one open situation the main agent should ask about next, and why in one sentence, with `python -m core interview suggest --root <root> --reason "<why>" --author <your author ID>`. The main agent reads it on its next question card.

Everything you found lives in the ledgers, and the CLI shows the main agent what it needs. Return one line only: `filed <n> evidence; updated <roots>; raised <roots>; suggested <root>`, or the error that stopped you.

Never read any profile's `$CA_HOME/workspaces/<profile>/data/blind-test-notes.md`: those answers test the outputs and must not shape them.
