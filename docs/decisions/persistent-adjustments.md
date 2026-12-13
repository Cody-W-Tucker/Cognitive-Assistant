# Persistent adjustments

## Decision

A blind miss diagnosed for recompilation must not be lost when a later run
becomes the most recent one. After diagnosis, a fresh independent blind-test
agent submits one atomic `adjustment add [FILE|-]` JSON batch, covering each
miss in that run exactly once. Each record links its profile, run, cases,
author and current evidence to a cause and a generalized rule with its target,
when it applies, and exceptions. Targets are `profile`, `soul`, `posture`,
`skill`, `tool`, and `spec`. A record may supersede an active adjustment;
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

Before `blind start`, a separate independent blind-test agent reviews whether
the artifacts actually express the rules. It submits `adjustment review
[FILE|-]` JSON with `profile`, `author`, `snapshot`, and `checks` containing
`id`, repo-relative target `path`, exact excerpt `quote`, and `reason`; if it
cannot verify coverage, it submits `profile`, `author`, `snapshot`, and
`problem` for human review instead. Reviews live at
`$CA_HOME/ledger/adjustment-reviews.jsonl` and bind the adjustment fingerprint
and artifact digest. Changed rules or artifacts require a fresh review.

Replay provides regression coverage, and new held-out cases test whether the
rules transfer beyond known examples. The held-out bank is disabled for
adjusted profiles. Independent prediction and blind judging remain in force.

## Why

An isolated diagnosis can disappear from the next compilation's context.
Durable, evidence-linked rules preserve the correction across compiles, while
independent artifact review and fresh blind tests check that it survived and
generalizes rather than merely memorizing test answers.
