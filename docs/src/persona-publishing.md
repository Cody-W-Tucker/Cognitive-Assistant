# Compile, confirm and publish

Once enough sourced situations are held, from ordinary work or an optional interview, Cognitive-Assistant compiles your persona artifacts. It tests them blind for repair, confirms them on independent real decisions and publishes finished outputs.

```mermaid
flowchart LR
    core["Persona core CLI"] -->|"compiles candidate profiles from held lessons"| drafts["Draft profiles and skills"]
    drafts -->|"blind test asks fresh questions through"| asker["Persona interview tools"]
    asker -->|"returns your verbatim answers"| core
    core -->|"compares soul and control predictions"| blind["Blind test"]
    blind -->|"misses route to"| repair["Diagnosis and repair"]
    repair -->|"revises drafts from the tested baseline"| drafts
    decisions["Real decisions with observed outcomes"] -->|"sealed, disjoint development and confirmation cases"| confirmation["Behavioral confirmation"]
    core -->|"freezes artifact digest and snapshot for"| confirmation
    confirmation -->|"passes only the exact confirmed artifacts to"| publish["Safe publishing"]
    you["You"] -->|"authorize a resume after three non-passing results"| confirmation
    evaluator["Independent evaluator"] -->|"submits paired actual-decision scores for every evaluated case"| confirmation
    publish -->|"writes changed files to"| prompts["Prompts repository"]
    blind -->|"finished scored answers the person explicitly imports"| retired["Retired-answer import"]
    retired -->|"saves verified development evidence, with provenance, under"| home["$CA_HOME private ledgers"]
```

| Part | How it's set up now | Lives in |
| --- | --- | --- |
| Persona core CLI | Compiles candidates, runs blind and confirmation tests, records adjustments and publishes changed files. | [persona/core/](../../persona/core/) |
| Persona interview tools | Records held-out answers, and reports blind and confirmation state beside each other. | [persona_tools.py](../../interview/persona_tools.py) |
| Behavioral confirmation | Seals real-decision cases, scores actual candidate and baseline agent decisions, and computes pass, fail or inconclusive. | [confirmation.py](../../persona/core/confirmation.py) |
| Retired-answer import | Imports finished scored retired answers as development evidence after the whole run is judged. | [retired.py](../../persona/core/retired.py) |
| Profile prompts | Supply existential and operational questionnaires, drafter prompts and schemas. | [persona/profiles/](../../persona/profiles/) |
| Artifact flake builder | Exposes compiled SOUL and skills to downstream flake consumers. | [artifacts.nix](../../persona/artifacts.nix) |
| Publish record | Tracks published file digests under the primary checkout, so linked worktrees share one hand-edit safeguard. | [publish.py](../../persona/core/publish.py) |

## Ensemble compile

Multiple independent drafter workers produce candidate profiles from your ledger, and a separate synthesis worker compares them to build your existential profile, operational profile, interaction posture, `SOUL.md` and skills.

## Blind testing and repair

The blind test now serves development, diagnosis and repair, not publication. Fresh blind predictors answer new questions using the new artifacts against a control predictor, without seeing your answers. An independent judge compares both predictions against what you actually say.

You can answer the new questions in a coding session or in a chat agent without the blind-test operations. That agent asks each question as written, without hints or its own view. It saves your whole answer verbatim for scoring later in a coding session.

With five judged new questions, the artifacts pass the blind test when they match at least 80% of your answers and at least two more than the control. When the matches are enough but the lead is not, the test asks up to two more questions, one at a time. After seven judged questions without that lead, the test fails. Questions drawn from situations already in your history do not decide the test. A miss there is a note, not a blocker.

When the new questions fail the test, a fresh worker diagnoses each held-out miss into a durable adjustment rule, a targeted follow-up question or human review. If every new answer matched but the control stayed close, diagnosis can route to a question or review, never a recompile. Repair compiles revise from the tested baseline without copying raw test text into your persona.

## Retired answers

After a blind round is finished and decided, you can turn a retired answer into development evidence for the next build. Importing stays manual and explicit; nothing imports automatically. Retiring either the original case or a banked copy keeps that question out of the bank for later runs.

- **What goes in:** one retired interview-notes entry whose question and answer match a held-out blind case, plus your claim and author for the evidence record.
- **What comes out:** verified evidence under `$CA_HOME` naming the case, run, blind profile and judgment. Rerunning the same import returns the existing record instead of a duplicate.
- **Who uses it:** You, through the persona core CLI. Pending, unscored, unretired or mismatched entries are refused, and quotes must come from the answer, not the question.
- **What it relies on:** every held-out case in the run having a single valid judgment, with the held-out verdict decided; the entry must match the recorded blind case.
- **What you can change:** whether to import at all, and which quoted passage or the whole answer to import.

## Behavioral confirmation

Only current artifacts with a passed confirmation clear the validate gate for publication. The blind ledger still records its history, but no longer gates publishing.

- **What goes in:** A sealed dataset of real decisions with observed outcomes and source provenance, never hypothetical cases. Its development and confirmation splits share no source session or task family. Confirmation cases must also be fresh against every prior run for that profile, in either split. The evaluator also submits paired actual-decision scores for every evaluated case.
- **What comes out:** A run frozen to the exact artifact digest, per-file hashes and a saved snapshot. The result scores actual candidate and baseline agent decisions on every evaluated case, records safety violations and judge calibration, and computes passed, failed or inconclusive itself. A result naming a different baseline is rejected.
- **Who uses it:** The validate gate checks each profile, keeping its adjustment coverage. The confirmation author must be independent of the main agent and of that profile's evidence, situation, prediction and adjustment producers. Shared producers count for both profiles, and adjustment authors count even when retired or superseded. Persona validation snapshots expose confirmation state alongside legacy blind state.
- **What it relies on:** Stored records naming the main agent or a producer at decision time are counted corrupt, so they cannot pass the gate or lift the attempt limit. Stored results whose outcome, reason or metrics disagree with their cases, safety, calibration and paired scoring are corrupt too. Zero baseline avoidable-repeat opportunities is inconclusive, because the reduction cannot be measured.
- **What you can change:** A pass needs every sealed case judged, at least five cases, 80% candidate matches, a two-case lead, no regression or safety violation, and a judge calibrated at 80% on five human-labeled examples. Paired actual-decision scoring for every case must also cut avoidable repeat objections by at least 25% on relevant opportunities, losing no baseline correctness or completion.

## Safe publishing

Only the exact artifacts that passed confirmation reach publishing, and confirmation itself never writes to your prompts repository. Publishing remains explicit.

Publishing copies the finished `SOUL.md` and compiled skills into your prompts repository and removes retired generated skills. Hand-written skills stay untouched.

If you edited a published or retired file directly, publishing refuses to overwrite or retire it until you fold the edit into the build or restore the file. Publishing from a linked worktree writes there but shares the publish record keyed by the primary checkout. Pre-`hermes/` paths count as the moved files only when the old path is absent and the new file matches the recorded digest. A build-scope override uses that same primary identity, so it stays valid across linked worktrees.
