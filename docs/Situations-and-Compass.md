# Situations and Compass

Evidence is the atomic layer; a situation clusters evidence IDs into a
four-direction compass. Evidence lives in the append-only
`$CA_HOME/ledger/evidence.jsonl`; situations live in
`$CA_HOME/ledger/situations.jsonl`; viability verdicts live in
`$CA_HOME/ledger/viability.jsonl`. Corrupt lines are skipped without hiding
valid rows and are reported by `doctor`.

## Evidence

An evidence object has nullable registered `profile`, a single-line `claim`
of at most 300 characters, non-empty `source` and `quote`, `kind`
(`observed`, `self-report`, or `hypothetical`) and `author` on new records,
optional `model`,
and optional `supersedes` current ID. Local files are checked deterministically:
the normalized quote must occur in the file or requested line range. A missing
file or quote rejects the object. Other locators, such as session IDs or URLs,
are retained as unverified. Current duplicate claim/source/quote triples are
rejected. Use `evidence check` to re-verify records after source drift.

## Situation record

Each row receives an ID and timestamp. It includes nullable profile, summary,
translation, reason, model, a grade from 0 to 3 with `grade_reason`, and compass
directions `north`, `west`, `east`, and `south`. Each direction contains
`findings`, current evidence IDs, and status `found`, `none found`, or
`needs research`. New records carry `author`; `open_questions` lists what only
the person can answer, and a verifier's `set_aside` reason settles a situation
that contributes nothing. Optional `skills` lists related skill slugs. Revisions append
with `supersedes`; old rows are not modified. Legacy records without grade
remain ungraded until a compass-compile card supersedes them.

## Semantic compilation

The CLI validates record shape, current evidence IDs, supersedes, append-only
history, and staleness. It does not assess direction fit or calculate grades.
The harness dispatches a compass-compile subagent to verify and relocate
misfiled evidence, rewrite direction findings, set statuses, and assign a grade
with a written reason. The prompt's rubric distinguishes semantic evidence:
North is origin context, constraints, and goals in play; West is recurrence
across separate cases; East is counterexamples, opposing pressures, and limits;
South is concrete actions, choices, and outcomes afterwards. Values,
self-description, and aspirations do not establish South.

Grade 3 requires all four semantically valid directions, real East
counterexamples or limits, at least two concrete South actions, and evidence
from more than one independent moment. Grade 2 requires at least one concrete
South action and three semantically valid directions. Grade 1 covers mostly
self-report, aspiration, misassignment, or no observed action; grade 0 means no
usable evidence. The CLI validates the grade as an integer from 0 to 3 but does
not validate the semantic decision. Handoff defaults to grade 2.

`situation show` and `situation handoff` expand each linked ID as described in the [CLI reference](CLI-and-Command-Reference.md#situations), flagging IDs missing from current evidence instead of expanding them. Use the handoff for downstream harness work; this repository does not
search sessions or call models.

## Discovery loop

The main agent interviews the person one question at a time. After each
answer it dispatches an evidence subagent in the background and asks the next
question. The evidence subagent files the answer's evidence and questionnaire
rows, searches available sources for real episodes, and links the evidence to
existing situations or raises new hypothetical drafts with open questions. The
next question card lists every situation and its open questions, so each
question can settle more.

A separate compass-compile subagent verifies each draft: it grades it, lists
what is still open, or sets it aside. When every row is covered and every
situation is settled or set aside, a viability verifier decides whether the
ledgers can compile a viable SOUL, or names the gaps to ask about. Compile
starts only from a current `viable` verdict. Evidence from a hypothetical
entry (heading ending `(hypothetical)`) can inform North, West, and East, never
South.
