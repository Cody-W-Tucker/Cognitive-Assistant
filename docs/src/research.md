# Investigate how agents work

Ask your agent to investigate recurring friction, test a claim about agent behavior, compare a capability against a simpler baseline or optimize a prompt over replay cases.

```mermaid
flowchart LR
    person["You"] -->|"names a decision and asks"| skill["Research skill"]
    skill -->|"samples, contrasts and freezes"| cli["Research CLI"]
    cli -->|"reads traces from"| langfuse["Langfuse"]
    langfuse -->|"returns evidence to"| cli
    cli -->|"produces packets, evaluations and findings"| skill
    skill -->|"returns numbered options or a conclusion"| person
    skill -->|"graduates recurring failures to"| enforcement["Tightest enforcement layer"]
```

| Part | How it's set up now | Lives in |
| --- | --- | --- |
| Research skill | Guides the question, evidence selection, independent review and final decision. | [SKILL.md](../../.agents/skills/research/SKILL.md) |
| Research CLI | Samples sessions, contrasts traces, freezes evaluations and validates options. | [research.py](../../langfuse/research.py) |
| Replay freeze and optimization | Splits replay cases and evaluates paired scores against the frozen split. | [optimize.py](../../langfuse/optimize.py), [freeze.py](../../langfuse/freeze.py) |
| Detector calibration | Calibrates a detector or model judge against human labels before trusting it. | [calibrate.py](../../langfuse/calibrate.py) |
| Evidence extraction | Extracts session evidence and supports discovery over sampled turns. | [evidence.py](../../langfuse/evidence.py) |

## What you experience

Instead of guessing from memory or rewriting prompts by feel, your agent pulls real session evidence from Langfuse, checks counterexamples and returns numbered, independently executable options backed by trace links.

- **Discover friction:** Your agent samples ordinary and clue-enriched sessions, separating isolated incidents from recurring behavioral patterns.
- **Test a claim or removal:** Before keeping, changing or removing a capability, your agent evaluates both benefits and harms across task types. Removing a capability that adds noise without beating a simpler baseline is a first-class result.
- **Optimize prompts on replays:** For iterative prompt or skill search, cases split into search and held-out families before tuning begins. The held-out split stays sealed until a winner is ready for confirmation.
- **Calibrate automated judges:** Before trusting a detector or model judge, calibrate it against your own human labels. Calibration reports whether the judge meets your bar or marks it provisional or failed.

## Intended surprises

An inconclusive finding is reported honestly instead of forced into a win. When evidence is missing, telemetry is absent or confounding leaves the decision open, your agent names the gap and what would settle it.

## Graduating findings

When trace research confirms a recurring failure, your agent routes it to the tightest enforcement layer instead of piling prose into `AGENTS.md`. Deterministic tool mistakes go to command guardrails, code patterns go to lint rules and judgment stays in targeted prompts.
