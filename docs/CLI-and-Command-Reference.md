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
- `interview add [--root ROOT ...] --title TEXT --question TEXT --answer TEXT --reading TEXT [--without-prediction]`
  appends a dated entry to the shared notes and prints its `NOTES:A-B` source.
  The `## ` heading names the date, every root (an ID resolves to its root;
  an unknown one is an error), and the title; the body holds `Question:`,
  the answer quoted verbatim, and `Tentative reading:`. `--answer -` reads the
  answer from stdin. It refuses while a predict card for a named root was
  issued after that root's latest prediction, so an answer never lands before
  its prediction; `--without-prediction` overrides that for a predictor that
  returned without recording.
- `interview follow-up --question TEXT --answer TEXT --reading TEXT` appends a
  `### Follow-up` subsection to the last entry and prints the entry's source.
  It refuses once that entry is filed (evidence or a skip cites it) or a
  comparison cites it.
- `interview skip --source NOTES:A-B --reason "WHY"` marks a notes entry that
  holds nothing to file (a procedural aside), at
  `$CA_HOME/ledger/interview-skips.jsonl`. `NOTES` must be the shared notes,
  `workspaces/interview/data/persona-interview-notes.md`.
- `interview suggest --root ROOT --reason "WHY" --author AUTHOR` records the
  open situation an evidence subagent thinks the main agent should ask about
  next, at `$CA_HOME/ledger/interview-suggestions.jsonl`. The question card
  lists the newest suggestions whose situation is still open and has not been
  predicted since.

One interview feeds every profile. An interview entry is filed once any
evidence cites it or it is skipped, whichever profile the evidence serves.

## Next step

`next [--profile P] [--stage S] [--predict ROOT [ROOT ...]] [--question TEXT] [--wave] [--viability] [--json]`
prints a deterministic step card with commands, the responsible agent, and an
expanded prompt when needed. Repeat `next` after completing the card. `--json`
returns the same card fields as JSON, including the full prompt: one object
for a single card, a list when `--wave` or several `--predict` roots print
several cards.

A main agent card prints its commands and prompt. A subagent card prints only
its card ID and a Dispatch line, which is all the main agent passes to the
subagent; the prompt and commands are written to `$CA_HOME/cards/ID.json`.
The ID is derived from what the card is for (an entry's line range, a
comparison's predictions, a situation record, a predicted root with the notes
length and question, a seed's categories, a viability fingerprint, or the
prompt itself), so printing the same pending work again gives the same card
and author. Every card carries a `profile` field
and prints a `Profile:` line when it is set; shared cards (evidence,
comparison, pose-a-hypothetical) have an empty profile and serve every
profile. Without `--profile`, the evidence, situations, and validate stages
prioritize unfinished gates, replaying both profiles before held-out cases.
`Then` preserves an explicit profile scope only. Evidence, situation-compass,
situation-predict, and blind-test cards carry their own `author` ID (`dispatch-<uuid>`), also
prepended to the prompt; the subagent sets it on every record it adds.

`card ID` prints a subagent card's author, commands, and prompt, and marks the
card claimed. A claimed card is never rewritten, and `next` prints it as
running with the minutes since its claim. A claim with no result after 30
minutes is stale: its subagent most likely stopped, for example at a usage
limit, so `next` prints the Dispatch line again, `--wave` stops counting it as
running, `--json` sets `claim_stale`, and the next `card ID` renews the claim.
Subagents return one line; what they record reaches the main agent on its next
question card.

- `next --stage interview` resumes at the current gate. The shared question
  card is a digest: progress, suggested next moves, the open
  (`hypothetical`) situations of every profile ranked with each one's last
  learning, the most recently changed situations, the evidence subagents'
  suggested next hypotheticals, unseeded categories, and viability gaps.
  Settled and set-aside situations appear only as counts. Open situations are
  ranked: grade 2 or higher and complete first (those whose last prediction
  missed after the rest), then those below grade 2, then those a posed
  question is already testing. A situation whose latest two non-void checks both missed
  its current hypothetical is left off.
- Three consecutive non-void misses on one root defer it across rewrites.
  With at least one settled situation, readiness review follows five checked
  turns, three turns without a match, exhaustion of open situations, or
  changed inputs after a verdict. Without a settled example, ten checked
  turns or no available roots prompt human review.
- `next --predict ROOT [ROOT ...] [--question TEXT]` returns one predictor
  card per root, each with its own author ID, for hypothetical situations of
  any profile (each situation's own profile is used; no `--profile` needed).
  `--question` is the question actually posed when it tests several
  situations at once; each predictor sees its situation's hypothetical and
  that question, which defaults to the hypothetical. The main agent dispatches
  every predictor in the background at once while posing the question. An
  unknown root is an error.
- `next --wave` prints every discovery card that can run in parallel now: an
  evidence card for every unfiled notes entry and one comparison card per
  answered entry, covering every unchecked prediction that entry answers;
  when none of those are pending, a compass-compile card for every situation
  awaiting compile or missed twice on its current hypothetical, and a seed
  card per profile with unseeded categories. When the wave drains, the wave
  itself falls through to the next gated step. Dispatch independent cards together in
  the background. It lists all pending work, so cards whose subagents are
  still running reappear marked claimed; do not dispatch those twice. A stale
  claim reappears with its Dispatch line instead.
- `next --profile P --viability` returns the viability verifier card for
  that profile for an explicit review.

Discovery work is served first, whichever profile is unhealthy: the newest
shared notes entry awaiting filing gets the evidence card; an entry that
answers unchecked predictions gets one comparison card for all of them,
dispatched to a comparer subagent (it need not wait for the entry to be
filed); a situation
awaiting compile in any profile, or whose current hypothetical missed twice,
gets the compass-compile card; questionnaire
categories of any profile that no situation (set-aside ones included) names
get the seed card. Then, per profile: a current `viable` verdict gets the
situations gate; otherwise `next` selects a readiness review, a question, or a pause for human review.
Viability, the situations gate, compile, the blind test, and skills stay per
profile. Compile cards start with `compile prepare` whenever
the active run predates the current viable verdict.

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
- `situation show ID`: prints the current record of the situation that ID belongs to, whether ID is its root or any earlier version, so its `id` is the one to supersede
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
- A compiled record cannot keep a hypothetical whose latest two non-void
  predictions both missed; the compiler rewrites it or sets the situation aside.

These checks compare recorded author IDs; separation of producers and
verifiers rests on each card carrying its own stable ID.

## Predictions

- `prediction template`
- `prediction add [FILE|-]`: a predictor's `profile` (or null, which takes
  the situation's profile), `situation` (ID or
  root), `prediction`, and `author`. The situation must not be settled or set
  aside and must have no unchecked prediction; the main agent cannot predict.
  The CLI records how many lines the notes held when the prediction was made.
- `prediction check ID [--source NOTES:A-B] [--author AUTHOR] --verdict matched|missed|void --learning TEXT`:
  a comparison of one prediction with the person's answer, recorded by the
  comparer subagent with the author ID from its card (`--author` defaults to
  `main agent`). The CLI rejects a check whose author made the prediction.
  Each prediction an answer tested is judged separately against the part of
  the answer that speaks to its situation. `matched` and `missed`
  require an entry that starts after the notes as they stood at prediction time
  and whose heading names the situation root; otherwise record `void`, which
  closes the prediction without counting. Pass `--source` for the answered entry;
  omit it when the person never answered this hypothetical. Record `void`
  with `--source` when the answered entry does not speak to that situation.
  The comparison card only offers such later entries, and never an entry
  already used by a check for the same situation.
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

New `not_yet` records require one question ending in `?` in `gaps`. Give
the decision it affects in `reason`. Old `not_yet` records trigger a fresh
review. Two consecutive blocked readiness reviews pause for human input.
After resolving the blocker use `next --profile P --viability` to reassess.

## Compile and alignment

- `compile prepare --profile P`
- `compile synthesize --profile P [--run ID]`
- `alignment-spec skeleton [--output FILE]`
- `alignment-spec build --cues FILE`

Prepare requires a current `viable` verdict and writes `draft-prompt.md` in a
new `$CA_HOME/compile/P/<run-id>/`, grouping each settled situation under the
questionnaire categories it names and listing other evidence separately. The compile gate accepts only a run
prepared after that verdict.
Prepare also records the run ID in `$CA_HOME/compile/P/active`; `next`,
`doctor`, and `compile synthesize` without `--run` all use that run, falling
back to the run with the newest `draft-prompt.md` when the pointer is absent.
Add at least three finished `candidate-<label>.md` files there before
synthesis. A drafter ends its candidate with `<!-- ca-candidate-complete -->`
once the whole profile is written; a candidate without that last line counts
as interrupted, is left out of synthesis, and gets a `finish interrupted
candidate` card that completes or rewrites it. A recompile that repairs a judged blind run instead revises that run's tested artifacts from `baseline/`; see [Persistent adjustments](decisions/persistent-adjustments.md). `doctor --stage compile` names
the active run, its finished and interrupted candidates, and the step it
stopped at, so a run cut off by a usage limit resumes with `next`.
Alignment skeleton creates editable cue JSON; build validates all ten cues and
writes the stamped alignment spec.

## Persistent adjustments

- `adjustment add [FILE|-]` accepts one atomic JSON batch covering each missed
  case of the current run diagnosed for `recompile` exactly once. A fresh,
  independent blind-test agent submits it, not the diagnosing, predicting, or
  judging agent. Each adjustment has `profile`, `run`, `cases` (case IDs),
  `author`, `evidence` (current evidence IDs), `target` (`profile`, `soul`,
  `posture`, `skill`, `tool`, or `spec`), `cause`, `rule`, `when`, and
  `unless`. An optional `supersedes` names an active adjustment to replace.
  To retire one instead, supply the common provenance fields plus
  `retire: true`, `supersedes`, and `reason`.
- `adjustment list --profile P [--json]` lists active adjustments.
- `adjustment review [FILE|-]` records an independent blind-test agent's
  artifact review before `blind start`. Submit JSON with `profile`, `author`,
  `snapshot`, and `checks`: one or more `{id, path, quote, reason}` objects
  identifying the adjustment, its repo-relative target path, an exact excerpt
  and why it covers the rule. If coverage cannot be verified, submit
  `{profile, author, snapshot, problem}` instead for human review.

Adjustments and reviews are append-only in
`$CA_HOME/ledger/adjustments.jsonl` and `adjustment-reviews.jsonl`, respectively.
Active generalized rules, not raw test text, carry through draft and synthesis
into artifacts. Changes to adjustments invalidate the compile. Review is bound
to the adjustment fingerprint and artifact digest, so either changing requires
a new review. See [Persistent adjustments](decisions/persistent-adjustments.md).

## Blind test

- `blind start --profile P` opens a run for the current compile stamp and a
  digest of the files the soul predictor reads (SOUL, posture, spec, human
  profile, and the profile's and tool skills), with one replay case per
  distinct matched interview entry in that profile and up to four
  held-out cases drawn from the bank: earlier held-out questions whose answers
  are recorded, whose case ID appears nowhere in the interview notes, that
  the outputs never missed, and whose answer contains no current evidence
  quote of 20 or more characters. `evidence add` rejects the blind test notes as a source.
  Banked cases reuse their recorded answer. At least one question is fresh.
  For a profile with active adjustments the bank is disabled: replay provides
  regression coverage and fresh held-out cases test transfer.
  Replay uses the original `Question:` or `Hypothetical:` and its first
  verbatim answer, never a rewritten situation prompt. Only the question
  goes to predictors. Headings, later follow-ups and tentative readings
  are excluded. Several settled roots can share one case. Missing or
  ambiguous citations pause validation. Earlier situation-prompt runs stay
  in the ledger but do not count toward current results, retries or repairs.
- `blind case [FILE|-]`: a held-out case writer's `profile`, `hypothetical`,
  `categories`, and `author`. Pass replay first. A run takes five held-out
  cases including banked ones, then one extra per perfect tie (at most two).
- `blind predict [FILE|-]`: `case`, `arm` (`soul` or `control`), `prediction`,
  and `author`. Each arm needs its own predictor, distinct from the case
  author. The CLI records the blind notes length at prediction time.
- `blind judge [FILE|-]`: `case`, `first` and `second` (`matched` or
  `missed`), `reason`, and `author`. The judge sees the two predictions as
  Prediction 1 and 2; the CLI maps them to arms by a hash of the case ID. A
  case is judged only once both predictions and the answer exist, and the
  judge cannot be a case or prediction author. No blind record may have the
  main agent as author.
- `blind show --profile P [--json]` reports the run, counts, and misses, flagging replay misses that matched in the previous judged run as regressed.
- `blind diagnose [FILE|-]` records a separate review of scored misses:
  `profile`, `run`, `author`, `reason`, and `action` (`recompile` for an
  omitted or conflicting rule, `interview` for one missing decision, or
  `review` for ambiguous cases). Repeated identical outputs, three failed
  runs since the last pass or resume, or a persistent tie stop for human review.
- `blind resume --profile P --reason TEXT --author WHO` records the person's
  decision to retry after the three-failed-runs stop. It applies only while
  that limit holds on the current run, names the person (not the main agent)
  as author, and restarts the failure count after that run, so diagnosis and
  recompilation continue and three more failures stop again.

Records are append-only at `$CA_HOME/ledger/blind.jsonl`. Held-out answers go
to `workspaces/P/data/blind-test-notes.md` under a heading naming the case ID,
written after both predictions. Only after scoring may a diagnosed gap
promote an answer to a new interview entry. The `validate` gate requires
nonempty passing replay and five or
more held-out cases, every case is judged, every soul prediction matched, and
the soul arm matched more cases than the control. A new compile stamp or any
change to the tested files needs a new run. A recompile diagnosis requires
adjustments covering every miss before prepare; compile carries active rules,
not raw test text.

## Skills and profiles

- `skill list [--json]`
- `skill review SLUG`
- `skill diff SLUG FILE`
- `python -m core list-profiles`
