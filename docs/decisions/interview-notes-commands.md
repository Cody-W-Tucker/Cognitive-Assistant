# Interview notes written through the CLI

Decided 2026-12-11. Extends [one interview for every profile](shared-interview.md).

## Decision

The main agent records answers with `interview add` and `interview follow-up`
instead of editing the notes by hand. Both commands only append, so the line
ranges that evidence, skips, predictions, and comparisons cite never shift,
and the main agent never rereads the notes to find where an entry goes.
`interview add` writes the dated `## ` heading from the roots it is given,
rejecting unknown ones, and prints the entry's source range.

`interview add` refuses while a predict card for a named root is newer than
that root's latest prediction. That turns "hold an answer that arrives before
its predictions are recorded" into a check, because an entry written before
its prediction can only be compared as void. `--without-prediction` covers a
predictor that returned without recording one.

`interview follow-up` extends only the last entry, and only while no
evidence, skip, or comparison cites it; after that, a follow-up is a new
entry, so nothing already filed silently grows.
