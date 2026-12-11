# Situations and Compass

Evidence is the atomic layer; a situation clusters evidence IDs into a
four-direction compass. Evidence lives in the append-only
`$CA_HOME/ledger/evidence.jsonl`; situations live in
`$CA_HOME/ledger/situations.jsonl`; predictions and their checks live in
`$CA_HOME/ledger/predictions.jsonl`; viability verdicts live in
`$CA_HOME/ledger/viability.jsonl`. Corrupt lines are skipped without hiding
valid rows and are reported by `doctor`.

## Evidence

An evidence object has nullable registered `profile`, a single-line `claim`
of at most 300 characters, non-empty `source` and `quote`, `author` on new
records, optional `model`,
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
`needs research`; a direction can cite many evidence lines. New records carry
`author`, the questionnaire `categories` the situation touches, and a
`hypothetical`: the "how would you approach this?" question that tests it. A
verifier's `set_aside` reason parks a situation: it contributes nothing to the compile, but any
producer may revive it with a pending draft on the same root, or fold its evidence into another
situation, when it turns out to fit. Optional `skills` lists related skill slugs. Revisions append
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
South is how the person acts or says they would approach it, and where it
leads.

Grade 3 requires all four semantically valid directions, real East
counterexamples or limits, South supported by a real episode beyond the
interview answer, and evidence from more than one independent moment. Grade 2
requires South and two other semantically valid directions, enough for an agent
to predict the approach. Grade 1 covers mostly self-description or
misassignment; grade 0 means no usable evidence. The CLI validates the grade as an integer from 0 to 3 but does
not validate the semantic decision. Handoff defaults to grade 2.

`situation show` and `situation handoff` expand each linked ID as described in the [CLI reference](CLI-and-Command-Reference.md#situations), flagging IDs missing from current evidence instead of expanding them. Use the handoff for downstream harness work; this repository does not
search sessions or call models.

## Discovery loop

The main agent's context is the costly one, so subagents return one line and
write everything else to the ledgers; the main agent sees their work as the
digest on its next question card (see the
[CLI reference](CLI-and-Command-Reference.md#next-step)).

A situation is the compass plus a prediction. The questionnaire's categories
seed situations; nobody tracks which question an answer covered.

1. A seed subagent raises situations for categories that have none, each
   with a hypothetical question. These start in the `hypothetical` state.
2. The main agent picks two to four open situations (state `hypothetical`), across profiles, that
   one concrete question can test, dispatches a predictor subagent per
   situation in the background at once, and poses the question to the
   person. Each predictor predicts the direction of the answer for its own
   situation from the ledgers and any source it can search, without seeing
   the answer.
3. The main agent appends the answer under a heading naming every situation
   root the question tested, runs `next --wave`, dispatches every card it
   prints in the background at once, and poses the next question. The
   evidence subagent splits the answer into atomic
   evidence, extends it from memories, past sessions, and other sources,
   places each line in the right direction of every situation it applies to,
   and raises new situations when the answer points somewhere uncovered.
4. A comparer subagent, which made none of the predictions, judges each
   prediction separately against the part of the answer that speaks to its
   situation and records whether it was directionally true, with what it
   taught, or `void` when the answer does not speak to that situation.
   Learnings feed the next predictor, the compiler, and the main agent's next
   pick.
5. A separate compiler verifies each updated compass, grades it, and sharpens
   its hypothetical. A situation is settled when its compass is at grade 2 or
   higher and its latest prediction of its current hypothetical matched. One
   answer can settle several situations at once. When the latest two
   predictions of a situation's current hypothetical both missed, the question
   card stops listing it and `next --wave` sends it to a compiler, which
   rewrites the hypothetical or sets the situation aside.
6. When the main agent judges the read is good enough, or the question card
   suggests it (no open situation left, 8 questions since the last verdict, or
   3 questions that settled nothing while most situations are settled), a viability verifier
   tests the settled situations against what is known about the person and
   records `viable` or `not_yet` with gaps. Compile starts only from a current
   `viable` verdict.
