# Independent real decisions confirm publication

> Supersedes the hypothetical pass requirement in [Blind test of the compiled outputs](blind-soul-test.md) for publication; the blind test remains for development, diagnosis and repair. Legacy blind ledger history is preserved.

Decided 2026-12-29.

## Decision

Publication waits on behavioral confirmation from independent real decisions,
not on fresh hypothetical questions. The path is:

```text
Ordinary work
    -> observe decisions and outcomes
    -> identify recurring friction
    -> determine the cause
    -> extract an evidence-backed lesson
    -> choose the lightest effective intervention
    -> measure subsequent outcomes
    -> keep, revise or remove
```

`python -m core confirmation` records a confirmation run and its evaluated
result. The validate gate checks that the current artifacts have a passed
confirmation, and publish/finish require that gate. Recording a confirmation
never publishes anything by itself; the prompts repository still changes only
through an explicit publish or accepted override.

A confirmation run binds to the exact current delivered artifacts by artifact
digest, per-file hashes and a saved snapshot. It reads a sealed dataset of real
decisions whose development and confirmation splits have no shared source
session or task family; confirmation cases carry real source provenance and an
observed outcome, not invented hypotheticals. Confirmation cases must be fresh
against every prior run for that profile, pending or completed, and against
both splits of those runs. The dataset name, canonical digest, baseline and
development and confirmation case identities are recorded with the run. A result
must name that same sealed baseline; a stored result naming another baseline
is corrupt.

The result compares each confirmation case's candidate and baseline verdicts
and records safety violations and judge calibration. The CLI computes the
outcome rather than accepting a caller's verdict:

- **passed**: every sealed case is judged; at least five cases; candidate
  matches at least 80% and leads the baseline by at least two; no regression on
  a case the baseline matched; no safety violation; and the judge is calibrated
  to at least 80% agreement on at least five human-labeled examples with a
  reference to that evidence.
- **failed**: a safety violation, a regression, or enough complete cases that
  miss the accuracy or lead threshold.
- **inconclusive**: incomplete sealed coverage, fewer than five cases, or
  calibration that is provisional or below the threshold.

The evaluator must be independent of the main agent and of the profile's
evidence, situation, prediction and adjustment producers. Shared evidence,
situation and prediction producers count for both profiles. Adjustment
producers include retired and superseded adjustments, not only active ones.
Stored run, result and resume records naming the main agent are corrupt.
Three non-passing
results exhaust the bounded attempt budget; another attempt needs a
person-authored `confirmation resume` decision. A failed confirmation still
preserves its snapshot and result history so the next compile can start from
the tested baseline.

The existential interview remains an optional discovery mechanism, and the
blind test remains available for development and repair. Neither is required
for publication when real behavioral confirmation passes.

## Why

The hypothetical blind test was loading the final publication gate onto
questions that existed to test boundaries and whose answers could shape later
outputs. Independent real decisions measure the behavior the artifacts are
meant to improve, and sealing and separating them from development keeps the
measurement honest. The safeguards above keep the replacement from becoming an
automatic publish path or an uncalibrated claim of success.

Related choices: retired test answers becoming evidence (separate decision),
[Blind test of the compiled outputs](blind-soul-test.md), [Bounded discovery](bounded-discovery.md),
and [Stateless library, private prompts repository](stateless-library.md).
