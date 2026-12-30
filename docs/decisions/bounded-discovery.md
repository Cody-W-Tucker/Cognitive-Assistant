# Draft when ready; measure prediction after compilation

> Superseded in part 2026-12-29: replay no longer gates the fresh blind test. See [Pass on new questions](blind-soul-test.md#pass-on-new-questions-2026-12-29).
>
> Superseded for publication 2026-12-29: [Independent real decisions confirm publication](behavioral-confirmation.md) replaces the hypothetical blind test at the validate gate. The blind test remains for development, diagnosis and repair, with its history preserved.

Readiness is a judgment about whether the evidence supports a useful draft.
Requiring the interviewer to anticipate every future situation kept moving
the finish line. This replaces the discretionary exit and unconditional
next question in the original interview and parallel interview decisions.

```mermaid
flowchart TD
    A[Interview] --> B{Enough information?}
    B -->|No| A
    B -->|Yes| C[Compile SOUL]
    C --> D[Automated replay]
    D -->|Representation failure| C
    D -->|Knowledge gap| E[Targeted interview]
    E --> C
    D -->|Pass| F[Fresh blind test]
    F -->|Representation failure| C
    F -->|Knowledge gap| E
    F -->|Pass| G[Done]
    F -->|Control ties| H[More discriminating test]
    H --> F
```

The CLI schedules reviews and enforces limits. Independent agents judge
whether recent answers change a decision rule and diagnose scored misses.
Defer repeated interview misses across rewrites. Stop for human review on
ambiguous cases or exhausted retries. A pause never authorizes a pass.
Corrected evidence goes through filing and readiness before recompilation.
The blind judge never sees the diagnosis or which arm produced a prediction.
Reserve at least one new question in each new five-case validation batch.
