# Situations and Compass

Evidence is the atomic layer; a situation clusters evidence IDs into a
four-direction compass. Evidence lives in the append-only
`$CA_HOME/ledger/evidence.jsonl`; situations live in
`$CA_HOME/ledger/situations.jsonl`. Corrupt lines are skipped without hiding
valid rows and are reported by `doctor`.

## Evidence

An evidence object has nullable registered `profile`, a single-line `claim`
of at most 300 characters, non-empty `source` and `quote`, optional `model`,
and optional `supersedes` current ID. Local files are checked deterministically:
the normalized quote must occur in the file or requested line range. A missing
file or quote rejects the object. Other locators, such as session IDs or URLs,
are retained as unverified. Current duplicate claim/source/quote triples are
rejected. Use `evidence check` to re-verify records after source drift.

## Situation record

Each row receives an ID, timestamp, and computed grade. It includes nullable
profile, summary, translation, reason, model, and compass directions `north`,
`west`, `east`, and `south`. Each direction contains string `findings` and an
array of current evidence IDs. Optional `skills` lists related skill slugs.
Revisions append with `supersedes`; old rows are not modified.

## Grade

Grade is computed from linked evidence IDs, never from an input grade. Grade 0
means no IDs; grade 1 means South is absent, fewer than three directions have
evidence, or fewer than three IDs are linked. Grade 2 requires South, at least
three evidenced directions, and three IDs total. Grade 3 requires all four
directions, at least two South IDs, and six IDs total. Missing South caps grade
at 1. Handoff defaults to grade 2.

`situation show` and `situation handoff` expand each linked ID into source and
quote. Use the handoff for downstream harness work; this repository does not
search sessions or call models.
