# Reusable interview capability

Decided 2026-12-21. Extends the [shared interview](shared-interview.md) and the [interview and situation discovery loop](interview-situation-loop.md).

> Superseded in part: the legacy `ca-workflow` driver and its card command have been removed. Persona workers run only through the shared interview loop and `persona_worker`. See [Persona interview](../src/persona-interview.md).

## Decision

The interview loop is a reusable capability that any subject can use. The model directs the conversation; the CLI only enforces the guarantees. Predictions come before answers, predictors never see answers, judges differ from predictors, the verdict is computed rather than set, and an override keeps the original verdict. Provenance separates the person's judgments from the agent's.

A working prediction is the trigger. A case holds after one match by default. A hypothetical tests only where a lesson stops applying, on its opposite edge, never a variation of the case's topic. The loop stops at the first match. Lessons describe how agents and the person work together; topic facts belong in memory, not in a held lesson.

Follow-up, 2026-12-21: the persona compass returned to the generic loop. Every case records North, West, East, and South evidence with `compass_set`, and a `found` direction needs a source. A case holds only when South is found with a source and East is found with a source or covered by a matched blind prediction. The verdict reports the compass statuses and a grade counting sourced found directions. When history already shows East, no hypothetical is asked. `persona_record_lesson` carries the case's real North, West, and East findings into the situation instead of placeholder text.

Consumers are opt-in through `.interviews/consumers.json` or `CA_INTERVIEW_CONSUMERS`; only bundled consumer modules load. This repository bundles two consumers. Alignment triages routing and mode mismatches for learning value, judges low-value cases itself under an `agent_triage` label, and ends in a Langfuse corrected output whose lesson and holds verdict are read from the case, never supplied by the caller. Persona turns held lessons into evidence and situations, and the blind SOUL test is the gate. A downstream project uses the loop with no consumer and writes its own deliverable.

Interview state is scoped per directory under `$CA_HOME`; reads never write. Consumers decide context and destination. The capability ships as packages `interview` and `interview-opencode` and as `lib.interviewOpenCode` for OpenCode, driven through PsychoScript so the model chooses the steps instead of a CLI router.

The alignment interviewer never asks the person for field values, yes/no answers, or approvals. It turns the person's free-form account into the record. Historical cases are reconstructed — goal, what was known, the exchange, later outcomes — before asking.

Persona workers are cards the model issues explicitly, claims exclusively with a token, and binds to project and profile. Reissuing a card with different instructions is refused; release it or use a new scope. Legacy `ca-workflow` cards keep working.

Automated tests, fixtures, and test-only flake checks were deliberately removed. The workflows themselves are the verification: drive them and observe the result.

## Why

Real model-run interviews taught the loop its shape. A router CLI would freeze the order of steps the model needs to choose. One generic loop with opt-in consumers lets alignment, persona, and downstream projects share the guarantees without sharing destinations.
