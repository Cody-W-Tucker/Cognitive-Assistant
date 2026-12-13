Independently verify the current {profile} artifacts against these adjustments:
{rules}

Allowed artifact paths and their targets:
{targets}

Read the artifacts. For each adjustment, find the exact passage in its named
target and explain why it changes the decision as intended, including the
exception. Look for conflicting guidance elsewhere. A matching keyword or
an unqualified rule is not enough. Do not edit, inspect blind data or predict.

Record with `python -m core adjustment review <review.json>`:
{"profile":"{profile}","snapshot":"{snapshot}","author":"<your author ID>","checks":[{"id":"<adjustment ID>","path":"<listed relative path>","quote":"<exact excerpt>","reason":"<why this preserves the distinction>"}]}
If anything is missing or conflicts, replace the entire checks field with
"problem":"<IDs, locations and reason for human review>".
Return only covered, review or the error.
