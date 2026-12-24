# Persistent adjustments

## Decision

A blind miss diagnosed for recompilation must not be lost when a later run
becomes the most recent one. After diagnosis, a fresh independent blind-test
agent submits one atomic `adjustment add [FILE|-]` JSON batch, covering each
miss in that run exactly once. Each record links its profile, run, cases,
author and current evidence to a cause and a generalized rule with its target,
when it applies, and exceptions. Targets are `profile`, `soul`, `posture`,
`skill`, and `spec`. A record may supersede an active adjustment;
retirement instead supplies `retire: true`, `supersedes`, and `reason` with
the provenance fields. `adjustment list --profile P` shows active rules.

The append-only ledger lives at `$CA_HOME/ledger/adjustments.jsonl`. Active
rules carry through compile draft and synthesis into the delivered artifacts,
without raw blind-test text. The leak guard rejects a whole secret line of 20
or more normalized characters and any contiguous verbatim span of 32 or more
normalized (whitespace-collapsed, case-folded) characters shared with a test
question or answer, even embedded in a different sentence. Shorter shared
phrases stay allowed, and semantic closeness without verbatim overlap stays
with independent review. A change to active adjustments invalidates compile.

Every persona-compile card for an artifact receives the active rules: shared
cards (posture, SOUL, alignment spec) get the shared-target rules of every
profile, and profile cards get all of that profile's rules. The rules bind each
artifact, not only the named target: the target states the rule with its when
and unless, and any other artifact covering the same behavior must follow it
and keep its limits. An earlier wording asked cards to preserve rules only "in
their named targets"; the posture writer then flattened a SOUL rule allowing
downtime after an affecting event into a blanket building default, and the
adjustment review paused on the contradiction.

Before `blind start`, a separate independent blind-test agent reviews whether
the artifacts actually express the rules. It submits `adjustment review
[FILE|-]` JSON with `profile`, `author`, `snapshot`, and `checks` containing
`id`, repo-relative target `path`, exact excerpt `quote`, and `reason`; if it
cannot verify coverage, it submits `profile`, `author`, `snapshot`, and
`problem` for human review instead. Reviews live at
`$CA_HOME/ledger/adjustment-reviews.jsonl` and bind the adjustment fingerprint
and artifact digest. Changed rules or artifacts require a fresh review.

Replay provides regression coverage, and new held-out cases test whether the
rules transfer beyond known examples. `blind start` copies the exact tested
artifacts to `$CA_HOME/blind/outputs/<digest>/` at repo-relative paths. A
recompile that repairs a judged run copies that run's snapshot into the compile
run as `baseline/` with its replay score: the draft prompt and synthesis carry
the tested profile as the starting point, and a baseline claim survives unless
an active correction replaces it or two candidates contradict it. Posture,
SOUL and skill cards then revise the tested copies instead of regenerating
them. A replay case that matched in the previous judged run and misses now is
flagged as regressed in `blind show` and in the diagnosis and adjustment
cards, which point at the earlier snapshot when one exists. The held-out bank is disabled for
adjusted profiles. Independent prediction and blind judging remain in force.

## Why

An isolated diagnosis can disappear from the next compilation's context.
Durable, evidence-linked rules preserve the correction across compiles, while
independent artifact review and fresh blind tests check that it survived and
generalizes rather than merely memorizing test answers.

Adjustments pin only the decisions that missed. When every repair recompile
redrafted from evidence, the two-of-three synthesis rule and fresh skill
writing dropped decisions that had passed, so fixing three misses lost four
matched cases (8/11 to 7/11). Revising the tested artifacts keeps what passed,
and flagging regressions turns any remaining loss into a diagnosed cause
rather than an unexplained new miss.

## 2026-12-15 follow-up

The prompts repository now holds only the finished `SOUL.md` and
`skills/<slug>/`. Review target paths and blind snapshots are relative to
`$CA_HOME`, where the build lives, not to that repository. See
[Where private and public data live](../src/persona-interview.md#where-private-and-public-data-live) for the current layout.
