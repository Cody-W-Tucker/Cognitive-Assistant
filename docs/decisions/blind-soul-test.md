# Blind test of the compiled outputs

> Superseded for publication 2026-12-29: [Independent real decisions confirm publication](behavioral-confirmation.md) replaces the hypothetical requirement at the validate gate. The blind test, its ledger and its historical runs remain for development, diagnosis and repair. Pass rule superseded 2026-12-29; see [Pass on new questions](#pass-on-new-questions-2026-12-29).

> Extended by [retired blind-test answers](retired-answer-reuse.md): after a round is finished and scored, its retired answers may be explicitly imported as development evidence.

> Extended by [bounded discovery](bounded-discovery.md): scored misses go through an independent diagnosis to recompile, targeted interview, or human review with retry limits. Its replay gate and perfect-tie rule are superseded below. See [Blind testing and repair](../src/persona-publishing.md#blind-testing-and-repair) for current behavior.

Decided 2026-12-11.

## Decision

After compile, a `validate` stage tests whether the compiled outputs (SOUL,
interaction posture, alignment spec, human profile, and skills) predict the
person. A predictor that reads only those outputs predicts the person's answer
to each case; a control predictor that knows nothing about the person predicts
the same cases. A blind judge, shown the two predictions unlabeled, records
whether each was directionally true.

Cases come from two sources. Replay cases are the settled situations'
hypotheticals with their matched answers; because those answers shaped the
outputs, passing them is a floor. Five held-out cases are new hypotheticals
written by a separate subagent and posed to the person after both predictions
are recorded; their answers stay in a separate notes file so they cannot
shape the outputs under test.

Held-out questions form a bank, except for profiles with active adjustments,
where the bank is disabled: replay covers regression and fresh held-out cases
test transfer (see [Persistent adjustments](persistent-adjustments.md)). A later run reuses earlier held-out questions
whose recorded answers never entered the interview notes, so recompiling the
same ledger against a new model is tested without asking the person anything
new; only a short or leaked bank needs fresh questions. A question leaves the bank
when its case ID (or a banked copy's ID) appears in the interview notes, when the outputs ever missed
it (its diagnosis routes to recompile, targeted interview, or human review), or when a current evidence
quote of 20 or more characters appears in its answer; active blind test notes can never be cited as
evidence, while finished scored retired answers follow [retired-answer reuse](retired-answer-reuse.md).
For banked cases the answer already exists while the predictors run, so
keeping it from them rests on the prompts, as for replay cases. The bank uses
the oldest eligible questions first. This serves the
ledger's purpose: build it once, and let any later compile prove itself
against it.

The test passes when every case matched and the outputs beat the control. Scored
misses go through an independent diagnosis to recompile, targeted interview,
or human review with retry limits; a recompile diagnosis requires adjustments
covering every miss before prepare, and compile carries the active rules rather
than the raw misses (see [Persistent adjustments](persistent-adjustments.md)). Any change to the compile stamp
or to the files the predictor reads needs a new run, so a later skill rewrite
is re-tested.

## Why

The person said:

> "At some end point, we want a final pass that would have predicted
> everything right, and that's the soul. The soul prompt with the skills should
> be able to predict every hypothetical situation."

> "if it got it right, and we're not just gaming the system, then it should be
> able to predict my answers."

The artifact-only predictor, held-out cases, unlabeled judging, and the
control arm are what keep the test from being gamed. The isolation is by
prompt: a harness that injects memories or past sessions into every subagent
can still leak context into a predictor, so run the predictors where that
injection is off.

## Superseding decision (2026-12-12)

The settled-hypothetical replay rule above is superseded: replay cases are the original primary interview question and its paired verbatim answer, one case per entry per profile, without post-answer hints.

## Pass on new questions (2026-12-29)

Only held-out cases decide the test. A profile passes with at least five judged
held-out cases when the outputs match at least 80% of them and at least two
more than the control. Enough matches without that lead means the questions
were too easy, so up to two extra cases are asked, one at a time, before it
counts as a failure. Replay cases are optional; their misses are notes and
block neither held-out cases nor the pass. A failed run is still diagnosed, and
a recompile still needs an adjustment for every held-out miss. A failed run in
which no held-out answer was wrong — only the lead over the control fell short
— can be diagnosed for interview or review but never for recompile, since the
persona made no mistake and harder questions are needed.

Requiring every case to match meant no persona ever passed. Over 23 runs in
December, repairs raised replay to a perfect score, but only five held-out
cases were ever judged, and the outputs and the control matched one each.
Replay measured memory of answers that had shaped the outputs. The person
agreed to this mark on 2026-12-29.
