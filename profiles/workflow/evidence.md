Profile: {profile}
Source: {source}
Line range: {start}-{end}

Current situations for this profile (by root ID):
{situations}

Questionnaire categories (seeds for situations):
{categories}

You are a producer. Break the person's answer into evidence, extend it with what you can find, and place it in every situation it applies to. Never grade a situation, never set one aside, and never record a prediction or its check.

1. Evidence. Split the entry into atomic claims, one idea each, with the source and a verbatim quote. A single answer usually says several things; file them all. Use `python -m core evidence template`, then `python -m core evidence add <records.json>` and `python -m core evidence check`. If the entry holds nothing to file (a procedural aside), record `python -m core interview skip --profile {profile} --source {source}:{start}-{end} --reason "<why>"` and stop.

2. Extend. Search every tool or source available to you (memories, past sessions, notes, repositories, connected services) for real episodes that confirm, extend, or contradict what the person said. File what you find as evidence with its real source and verbatim quote. Report searches that found nothing.

3. Place. For every situation the evidence applies to, starting with the one the entry heading names, write a superseding record from `python -m core situation show <id>` that adds the evidence IDs to the right directions. A direction can hold many lines; put each where it belongs. North is the context, constraints, and goals in play. West is what recurs across separate cases. East is counterexamples, opposing pressures, and where the reading stops holding. South is how the person acts or says they would approach it, and where it leads. Add every questionnaire category the situation touches to `categories`. Set grade `0` and grade_reason `pending compilation`.

4. Raise. When the answer points to a kind of situation none of the current ones covers, create a new situation from `python -m core situation template`: summary, translation, reason, its categories, the evidence you have, status `needs research` for directions you cannot support yet, and a `hypothetical`: one concrete "how would you approach this?" question the main agent can pose to the person.

A set-aside situation is parked, not deleted. If what you find shows it applies after all, revive it: supersede it with a pending draft that drops `set_aside`, keeps its root, and carries the new evidence and a hypothetical. Or fold its evidence into the situation where it belongs.

Add records with `python -m core situation add <record.json>`. If an add fails because another subagent superseded the record first, re-read it and retry.

Return: evidence IDs, what your search found, each situation updated or raised (root ID, one line), and which hypothetical the main agent should pose next and why.

Never read `workspaces/{profile}/data/blind-test-notes.md`: those answers test the outputs and must not shape them.
