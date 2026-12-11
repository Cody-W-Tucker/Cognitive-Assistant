# CLI Reference

Run `python -m core <command> --help`; the flake package exposes the same
interface as `ca`. Runtime ledgers and compile runs live under `$CA_HOME`.

## Doctor

`doctor [--stage interview|evidence|situations|compile|validate|skills] [--profile P] [--json] [--stamp [--write]]`

Stages are process gates. Overall mode reports every gate, current stage, corrupt evidence/situation
ledger line counts, and the compile stamp.
`--stage S` reports only that gate and exits 0 only when it passes. The `Next:`
line points to `python -m core next`. Thresholds are constants in
`core/doctor.py`.

`doctor --stamp --write` replaces existing stamps in all three alignment
artifacts and writes one current stamp as the last line (missing files are
skipped with a notice).

Interview commands:

- `interview seeds --profile P` lists the questionnaire categories, with their
  goals and questions, that seed situations. The questionnaire is a seed, not
  a checklist; nothing records which question an answer covered.
- `interview skip --source NOTES:A-B --reason "WHY"` marks a notes entry that
  holds nothing to file (a procedural aside), at
  `$CA_HOME/ledger/interview-skips.jsonl`. `NOTES` must be the shared notes,
  `workspaces/interview/data/persona-interview-notes.md`.

One interview feeds every profile. An interview entry is filed once any
evidence cites it or it is skipped, whichever profile the evidence serves.

## Next step

`next [--profile P] [--stage S] [--predict ROOT] [--viability] [--json]` prints
a deterministic step card with commands, the responsible agent, and an
expanded prompt when needed. Repeat `next` after completing the card. `--json`
returns the same card fields as JSON. Every card carries a `profile` field
and prints a `Profile:` line when it is set; shared cards (evidence,
comparison, pose-a-hypothetical) have an empty profile and serve every
profile. Without `--profile`, the evidence, situations, and validate stages
pick the first profile whose gate fails, and a per-profile card's `Then`
names that profile. Evidence, situation-compass,
situation-predict, and blind-test cards carry a fresh `author` ID (`dispatch-<uuid>`), also
prepended to the prompt; the subagent sets it on every record it adds.

- `next --stage interview` returns the main agent's shared pose-a-hypothetical
  card, listing every profile's situations, unseeded categories, and
  viability gaps.
- `next --predict ROOT` returns the predictor card for a hypothetical
  situation of any profile (the situation's own profile is used; no
  `--profile` needed); the main agent dispatches it in the background while
  posing the hypothetical.
- `next --profile P --viability` returns the viability verifier card for
  that profile; the main agent decides when to call it.

Discovery work is served first, whichever profile is unhealthy: the newest
shared notes entry awaiting filing gets the evidence card; a prediction whose
answer entry is filed gets the main agent's comparison card; a situation
awaiting compile in any profile gets the compass-compile card; questionnaire
categories of any profile that no situation (set-aside ones included) names
get the seed card. Then, per profile: a current `viable` verdict gets the
situations gate; otherwise the main agent gets the pose-a-hypothetical card.
Viability, the situations gate, compile, the blind test, and skills stay per
profile. Compile cards start with `compile prepare` whenever
the latest run predates the current viable verdict.

## Evidence

- `evidence template`
- `evidence add [FILE|-]` accepts one JSON object or a list; stdin is default.
  New records require `author`. Sources in the blind test notes
  (`workspaces/P/data/blind-test-notes.md`) are rejected: blind test answers
  cannot become evidence.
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

New records require `author`, a `profile`, a `hypothetical` (the "how would
you approach this?" question for the person) unless set aside, and
`categories` naming at least one questionnaire category of that profile.
`set_aside` holds a verifier's reason. A situation's stable identity is its
`root`: the first record of its supersedes chain, shown by `situation list`.
The CLI reports each current situation's state from recorded fields:

- `set aside`.
- `awaiting compile`: a draft with evidence, a record citing superseded
  evidence, a record without a hypothetical, or a compiled record with a
  direction still `needs research`.
- `settled`: compiled at grade 2 or higher with every direction `found` or
  `none found`, and the latest non-void check for its root `matched` a
  prediction of the record's current hypothetical.
- `hypothetical`: everything else; it needs the person's answer.

At add time the CLI enforces:

- A graded or set-aside record supersedes the record it verifies. Its
  `author` appears nowhere in that record's supersedes chain, filed none of the
  evidence it cites, and made no prediction for the situation.
- A record cannot supersede another profile's situation.
- A compiled record sets every direction `found` or `none found`.
- A set-aside record has grade 0 and a non-pending `grade_reason`.

These checks compare recorded author IDs; separation of producers and
verifiers rests on each card issuing a fresh ID.

## Predictions

- `prediction template`
- `prediction add [FILE|-]`: a predictor's `profile`, `situation` (ID or
  root), `prediction`, and `author`. The situation must not be settled or set
  aside and must have no unchecked prediction; the main agent cannot predict.
  The CLI records how many lines the notes held when the prediction was made.
- `prediction check ID [--source NOTES:A-B] --verdict matched|missed|void --learning TEXT`:
  the main agent's comparison with the person's answer. `matched` and `missed`
  require an entry that starts after the notes as they stood at prediction time
  and whose heading names the situation root; otherwise record `void`, which
  closes the prediction without counting. Pass `--source` for the answered entry;
  omit it when the person never answered this hypothetical. The comparison card only
  offers such later entries.
- `prediction list [--profile P] [--json]`

Predictions and checks are append-only at `$CA_HOME/ledger/predictions.jsonl`.
A prediction is matched when it was directionally true; learnings appear on
the next pose, predictor, and compile cards.

## Viability

- `viability template`
- `viability add [FILE|-]`
- `viability show --profile P [--json]`

Verdicts are append-only at `$CA_HOME/ledger/viability.jsonl`: `profile`,
`verdict` (`viable` or `not_yet`), `reason`, `gaps` (required for `not_yet`),
and `author`. The CLI stamps a fingerprint of the profile's current evidence,
situations, and prediction records; a verdict is current only while that
fingerprint matches. Add rejects the main agent and any author who produced the
profile's evidence, situations, or predictions, and rejects `viable` unless at
least one situation is settled, none is awaiting compile, and no answered
prediction awaits comparison.

## Compile and alignment

- `compile prepare --profile P`
- `compile synthesize --profile P [--run ID]`
- `alignment-spec skeleton [--output FILE]`
- `alignment-spec build --cues FILE`

Prepare requires a current `viable` verdict and writes `draft-prompt.md` in a
new `$CA_HOME/compile/P/<run-id>/`, grouping each settled situation under the
questionnaire categories it names and listing other evidence separately. The compile gate accepts only a run
prepared after that verdict.
Add at least three `candidate-<label>.md` files there before synthesis.
Alignment skeleton creates editable cue JSON; build validates all ten cues and
writes the stamped alignment spec.

## Blind test

- `blind start --profile P` opens a run for the current compile stamp and a
  digest of the files the soul predictor reads (SOUL, posture, spec, human
  profile, and the profile's and tool skills), with one replay case per
  settled situation (its hypothetical and the matched answer) and up to five
  held-out cases drawn from the bank: earlier held-out questions whose answers
  are recorded, whose case ID appears nowhere in the interview notes, that
  the outputs never missed, and whose answer contains no current evidence
  quote of 20 or more characters. `evidence add` rejects the blind test notes as a source.
  Banked cases reuse their recorded answer, so a recompile against a new model
  needs no new answers from the person unless the bank runs short.
- `blind case [FILE|-]`: a held-out case writer's `profile`, `hypothetical`,
  `categories`, and `author`. A run takes exactly five held-out cases,
  banked ones included.
- `blind predict [FILE|-]`: `case`, `arm` (`soul` or `control`), `prediction`,
  and `author`. Each arm needs its own predictor, distinct from the case
  author. The CLI records the blind notes length at prediction time.
- `blind judge [FILE|-]`: `case`, `first` and `second` (`matched` or
  `missed`), `reason`, and `author`. The judge sees the two predictions as
  Prediction 1 and 2; the CLI maps them to arms by a hash of the case ID. A
  case is judged only once both predictions and the answer exist, and the
  judge cannot be a case or prediction author. No blind record may have the
  main agent as author.
- `blind show --profile P [--json]` reports the run, counts, and misses.

Records are append-only at `$CA_HOME/ledger/blind.jsonl`. Held-out answers go
to `workspaces/P/data/blind-test-notes.md` under a heading naming the case ID,
written after both predictions; they never enter the interview notes or the
evidence ledger. The `validate` gate passes when the current run has five or
more held-out cases, every case is judged, every soul prediction matched, and
the soul arm matched more cases than the control. A new compile stamp or any
change to the tested files needs a new run. `compile prepare` lists the last completed run's misses in the draft
prompt.

## Skills and profiles

- `skill list [--json]`
- `skill review SLUG`
- `skill diff SLUG FILE`
- `python -m core list-profiles`
