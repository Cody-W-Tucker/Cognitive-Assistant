# One interview for every profile

> Superseded in part: the `next` and `next --predict ROOT` commands have been removed, and the legacy `ca-workflow plan` driver has been removed. The primary path runs through the shared interview loop (see [Reusable interview capability](interview-capability.md)). See the [CLI reference](../persona/cli-reference.md#doctor).

Decided 2026-12-11. Extends the [interview and situation discovery loop](interview-situation-loop.md).

## Decision

There is one interview, and it feeds every profile. Its notes live at
`$CA_HOME/workspaces/interview/data/persona-interview-notes.md`. An entry is filed when
any evidence cites it or `interview skip` records it, whichever profile the
evidence serves; `interview skip` takes no `--profile`.

The interview cards are shared. The pose-a-hypothetical card lists every
profile's situations, unseeded categories, and viability gaps, and the main
agent picks the hypothetical that would teach the most across profiles.
`next --predict ROOT` uses the situation's own profile. The evidence card
lists every profile's situations and categories; the evidence subagent sets
evidence `profile` to null, places each line into the situations of every
profile it touches, and raises new situations in whichever profile fits. A
situation still belongs to exactly one profile. Comparison cards are shared.
Each `next` card carries a `profile` field, empty for shared cards.

Discovery work (filing entries, comparisons, compass compiles, and seeding
unseeded categories of any profile) is served whichever profile is unhealthy.
Viability, the situations gate, compile, the blind test, and skills stay per
profile, so each profile's outputs are still compiled and tested on their own.

## Why

The person said:

> "operational aspects are underpinned by existential ones, and the inverse
> is true. So the old profile separation is only mechanical ... but the
> interview process, they are one and the same."

A separate interview per profile took two to four hours per profile. One shared interview, whose
answers land in both profiles, aims to bring that to about thirty minutes.
