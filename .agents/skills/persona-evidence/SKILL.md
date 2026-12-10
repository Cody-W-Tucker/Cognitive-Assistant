---
name: persona-evidence
description: Convert specifically identified source material into atomic, traceable evidence records for a registered profile.
---

## When To Use
Use as a subagent stage when interview notes, files the person identified, or sessions they pointed to need to become evidence records.

## Record Evidence
1. Read only the sources you were given: interview-notes line ranges, named files, or named sessions.
2. For each point you are certain of, write one record with:
   - `claim`: one line, at most 300 characters, stating one thing about the person;
   - `quote`: the exact text from the source that shows it;
   - `source`: `path:START-END` for local files (the CLI verifies the quote there), or the session id or URL otherwise;
   - `profile`: `existential`, `operational`, or `null` when it applies to both;
   - `model`: your model label.
   Get the shape from `python -m core evidence template`. When a point needs two quotes, write two records.
3. Save the records as a JSON list and run `python -m core evidence add FILE`. Each line of output is `<id> verified=<true|false>`. If the command rejects the batch, fix the named record (usually the quote or line range) and rerun.
4. Run `python -m core evidence check` to re-verify stored records. To correct one, add a new record with `"supersedes": "<old id>"`.
5. Run `python -m core doctor --stage evidence --profile <profile>`. Repeat steps 1-4 with more of the given sources until it reports `Gate passed`.
6. Return the new evidence IDs, verified and unverified counts, and the gate result.
