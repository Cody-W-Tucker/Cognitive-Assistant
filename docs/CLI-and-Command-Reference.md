# CLI Reference

Run `python -m core <command> --help`; the flake package exposes the same
interface as `ca`. Runtime ledgers and compile runs live under `$CA_HOME`.

## Doctor

`doctor [--stage interview|evidence|situations|compile|skills] [--profile P] [--json] [--stamp [--write]]`

Stages are process gates. Overall mode reports every gate, current stage, corrupt evidence/situation
ledger line counts, and the compile stamp.
`--stage S` reports only that gate and exits 0 only when it passes. The `Next:`
line points to `python -m core next`. Thresholds are constants in
`core/doctor.py`.

`doctor --stamp --write` replaces existing stamps in all three alignment
artifacts and writes one current stamp as the last line (missing files are
skipped with a notice).

Interview coverage is append-only at `$CA_HOME/ledger/interview-coverage.jsonl`:

- `interview rows --profile P` lists stable row IDs, category, goal, and element.
- `interview answered --profile P --source NOTES:A-B --row ID [--row ID ...]`
  records every questionnaire row substantively answered by an entry.
- `interview answered --profile P --source NOTES:A-B --none --reason "WHY"`
  records that an entry (skip, refusal, procedural aside) answers no row;
  mutually exclusive with `--row`. A none record clears the entry without evidence.

## Next step

`next [--profile P] [--stage S] [--json]` prints a deterministic step card with
commands, the responsible agent, and an expanded prompt when needed. Repeat
`next` after completing the card. `--json` returns the same card fields as JSON.
Every evidence and situation-compass card carries a fresh `author` ID
(`dispatch-<uuid>`), also prepended to its prompt; the subagent sets it on every record it adds.
`next --stage interview` always returns the main agent's question card, so the
main agent can ask the next question while an evidence subagent files the last
answer in the background.

Card order for a profile: the newest interview entry awaiting filing gets the
evidence card; uncovered rows, or fewer than three evidence records, get the
question card; then a situation awaiting compile
gets the compass-compile card; a situation with open questions gets the
question card; with every situation settled or set aside, a missing or stale
viability verdict gets the viability card, `not_yet` gets the question card
with its gaps, and `viable` gets the situations gate. Compile cards start with
`compile prepare` whenever the latest run predates the current viable verdict.
Producer and verifier cards (`persona-evidence`, `situation-compass`) carry an
author ID.

## Evidence

- `evidence template`
- `evidence add [FILE|-]` accepts one JSON object or a list; stdin is default.
  New records require `kind` (`observed`, `self-report`, or `hypothetical`) and
  `author`; stored records without them still load. Evidence whose source line
  falls in a notes entry headed `## ... (hypothetical)` must have kind
  `hypothetical`.
- `evidence list [--profile P] [--unlinked] [--json]`
- `evidence show ID`
- `evidence check [ID ...]`

Evidence is append-only at `$CA_HOME/ledger/evidence.jsonl`. Local file sources
must contain the quote verbatim after whitespace normalization; line locators
use `path:LINE` or `path:START-END`. Non-file locators are unverified. Duplicate
current claims are rejected; revisions use `supersedes`.

## Situations

- `situation template`
- `situation add [FILE|-]`
- `situation list [--min-grade G] [--profile P] [--state S] [--json]`
- `situation show ID`
- `situation handoff [--min-grade G] [--limit N] [--profile P] [--output FILE]`

Compass directions hold evidence IDs, not copied quotes. IDs must refer to
current evidence. Each direction records `findings` and a status (`found`,
`none found`, or `needs research`); `findings` must be non-empty when the
status is `found` or `none found`. Every new record includes a `grade` integer
from 0 to 3 and non-empty `grade_reason`; these are authored by the
compass-compile subagent, not computed by the CLI. `grade_reason
"pending compilation"` is reserved for ungraded drafts. Optional `skills` associates
skills with a situation. Show and handoff expand IDs into their source and
quote; IDs missing from current evidence expand to a
`missing_from_current_evidence` marker instead and must be re-grounded in
current IDs. Handoff includes the recorded grade reason.

New records require `author`, and may carry `open_questions` (what only the
person can answer) and `set_aside` (a verifier's reason). The CLI reports each
current situation's state from recorded fields: `set aside`; `awaiting compile`
for drafts and for records citing superseded evidence; `settled` at grade 2 or
higher with every direction `found` or `none found`; otherwise `open questions`.
At add time it enforces:

- A graded or set-aside record supersedes the record it verifies, and its
  `author` appears nowhere in that record's supersedes chain.
- A compiled record sets every direction `found` or `none found`; below grade
  2 it lists `open_questions`.
- A set-aside record has grade 0 and a non-pending `grade_reason`.
- South never cites evidence of kind `hypothetical`.

These checks compare recorded author IDs; separation of producers and
verifiers rests on each card issuing a fresh ID.

## Viability

- `viability template`
- `viability add [FILE|-]`
- `viability show --profile P [--json]`

Verdicts are append-only at `$CA_HOME/ledger/viability.jsonl`: `profile`,
`verdict` (`viable` or `not_yet`), `reason`, `gaps` (required for `not_yet`),
and `author`. The CLI stamps a fingerprint of the profile's current evidence,
situations, and coverage records; a verdict is current only while that
fingerprint matches. Add rejects an author who produced any of the profile's
evidence or situations, and rejects `viable` unless every row is covered, at
least one situation is settled, and none is open.

## Compile and alignment

- `compile prepare --profile P`
- `compile synthesize --profile P [--run ID]`
- `alignment-spec skeleton [--output FILE]`
- `alignment-spec build --cues FILE`

Prepare requires a current `viable` verdict and writes `draft-prompt.md` in a
new `$CA_HOME/compile/P/<run-id>/`. The compile gate accepts only a run
prepared after that verdict.
Add at least three `candidate-<label>.md` files there before synthesis.
Alignment skeleton creates editable cue JSON; build validates all ten cues and
writes the stamped alignment spec.

## Skills and profiles

- `skill list [--json]`
- `skill review SLUG`
- `skill diff SLUG FILE`
- `python -m core list-profiles`
