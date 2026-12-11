Profile: {profile}
Source: {source}
Line range: {start}-{end}

Read the cited range and create evidence records with precise claims, source, and verbatim quotes. Use `python -m core evidence template`, write records, then run `python -m core evidence add <records.json>` and `python -m core evidence check`. Return created IDs and verification results. Gate with `python -m core doctor --stage evidence`.

Also decide which questionnaire rows this entry substantively answers, including rows in any category. Get the valid row IDs and labels with `python -m core interview rows --profile {profile}`. Record every covered row (repeat `--row`) for this entry:
`python -m core interview answered --profile {profile} --source {source}:{start}-{end} --row <row-id>`.
An answer may cover multiple rows; do not mark a row merely because it was asked. When the entry substantively answers no row (a skip, refusal, or procedural aside), record that explicitly instead:
`python -m core interview answered --profile {profile} --source {source}:{start}-{end} --none --reason "<why no row applies>"`.
A none record clears the entry on its own; no evidence record is then required for it.
