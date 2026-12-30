# Retired blind-test answers become development evidence

Decided 2026-12-29.

## Decision

A finished, scored blind-test answer may be explicitly imported into the
private evidence ledger as development material once it has been retired out
of the test and into the shared interview notes under a
`Retired <profile> test answer` heading naming its blind case.

`python -m core retired` owns this workflow through `persona/core/retired.py`.
`retired list` reports which retired notes entries are eligible, already
imported or blocked. `retired import` takes one record or a list with `case`,
`claim`, `author` and an optional `quote` from the answer, `profile` and
`model`. Omitting `quote` imports the whole verbatim answer. The record keeps
the evidence ledger's verified source range in the interview notes and adds
provenance naming the retired-test-answer kind, development use, blind case,
run, blind profile and judgment. Evidence `profile` defaults to null, the
shared convention for the person's words, while provenance keeps the blind
profile.

Import is allowed only when the held-out case's whole run is finished and
scored: every held-out case in the run has a single case row and a single
valid judgment, and the held-out verdict is decided. The retired notes
entry's question and answer must match the recorded blind case, and the quote must come from the answer lines rather than
the question or tentative reading. Pending runs, unscored cases, unretired test
notes and entries that do not match the blind record are refused. The retired
notes entry keeps the case in the interview notes — naming either the original
case or a banked copy of it — so the blind bank cannot reuse it.

Import takes the evidence, blind and interview-notes locks, validates the whole
batch before writing, and is idempotent: rerunning the same claim, source and
quote returns the existing current evidence record with its matching
provenance instead of adding a duplicate or accepting a conflicting record.

No publishing gate changes, ledger migration or automatic import are part of
this decision. Existing evidence records stay as they are, and all imported
content remains under `$CA_HOME`.

## Why

The person agreed that test answers can be used after their evaluation round,
but the earlier rule blocked held-out answers everywhere and required a manual
move into the interview notes plus ad hoc evidence filing. Manual filing lost
provenance, could be repeated into duplicates, and did not check that the round
was finished, scored and actually retired. Treating retired answers explicitly
as development evidence keeps them out of independent confirmation while
letting the next persona build learn from what the person already said.
