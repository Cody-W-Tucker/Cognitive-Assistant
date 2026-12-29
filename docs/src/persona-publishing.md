# Compile, blind-test and publish

Once your interview holds enough sourced situations, Cognitive-Assistant compiles your persona artifacts through independent drafts, tests them blind and publishes finished outputs to your prompts repository.

## Ensemble compile

Multiple independent drafter workers produce candidate profiles from your ledger, and a separate synthesis worker compares them to build your existential profile, operational profile, interaction posture, `SOUL.md` and skills.

## Blind testing and repair

Before anything publishes, fresh blind predictors answer new questions using the new artifacts against a control predictor, without seeing your answers. An independent judge compares both predictions against what you actually say.

You can answer the new questions in a coding session or in a chat agent without the blind-test operations. That agent asks each question as written, without hints or its own view. It saves your whole answer verbatim for scoring later in a coding session.

With five judged new questions, the artifacts pass when they match at least 80% of your answers and at least two more than the control. When the matches are enough but the lead is not, the test asks up to two more questions, one at a time. After seven judged questions without that lead, the test fails. Questions drawn from situations already in your history do not decide the test. A miss there is a note, not a blocker.

When the new questions fail the test, a fresh worker diagnoses each held-out miss into a durable adjustment rule, a targeted follow-up question or human review. If every new answer matched but the control stayed close, diagnosis can route to a question or review, never a recompile. Repair compiles revise from the tested baseline without copying raw test text into your persona.

## Safe publishing

Publishing copies the finished `SOUL.md` and compiled skills into your prompts repository and removes retired generated skills. Hand-written skills stay untouched.

If you edited a published file directly in your prompts repository, publishing refuses to overwrite it until you fold the edit into the build or restore the file. You can also record an explicit build-scope override to publish a reviewed build directly.

## How it's built

- [Persona core CLI](../../persona/core/)
- [Persona interview tools](../../interview/persona_tools.py)
- [Alignment and profile templates](../../persona/profiles/)
- [Artifact flake builder](../../persona/artifacts.nix)
