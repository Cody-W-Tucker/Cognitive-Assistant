# Read traces, versions and scores

Langfuse is the native system of record for agent behavior. Cognitive-Assistant wires version attribution, clean tool names and automated scorers so every trace tells you what ran and whether it helped.

```mermaid
flowchart LR
    prompts["Prompts repository"] -->|"merges to the default branch"| publisher["Prompt publisher"]
    publisher -->|"writes prompt and skill versions to"| langfuse["Langfuse"]
    harnesses["OpenCode, Pi and Hermes"] -->|"send traces through"| collector["OpenTelemetry normalizer"]
    collector -->|"writes normalized traces to"| langfuse
    langfuse -->|"traces selected"| memory["Memory observe scorer"]
    langfuse -->|"turns sampled"| radar["Mode radar"]
    memory -->|"writes observation scores to"| langfuse
    radar -->|"writes mismatch scores to"| langfuse
```

| Part | How it's set up now | Lives in |
| --- | --- | --- |
| Prompt and skill publisher | Publishes updated instructions, bot profiles and skills to Langfuse versions. | [push.py](../../langfuse/push.py), [after-merge.sh](../../langfuse/after-merge.sh) |
| Harness plugins | Stamp traces and skill loads with published versions in OpenCode, Pi and Hermes. | [langfuse/](../../langfuse/) |
| OpenTelemetry normalizer | Collapses equivalent tool aliases and marks No Mistakes pipeline waits. | [otel.nix](../../harness/otel.nix) |
| Memory observe scorer | Checks whether Deja and Hindsight memory lookups returned useful context. | [memory.py](../../langfuse/memory.py) |
| Mode radar scorer | Classifies turns by mode and flags mismatches for alignment review. | [mode_radar.py](../../langfuse/mode_radar.py), [laya-classifier.nix](../../langfuse/laya-classifier.nix) |

## Prompt and skill version attribution

When a prompts repository merges to its default branch, `after-merge` publishes updated instructions, bot profiles and skills to Langfuse as new production versions. Local experiment pushes publish under `dev`.

OpenCode, Pi and Hermes stamp each trace and skill load with the exact published versions the agent received. That lets you compare cost, speed and corrections before and after a prompt change.

If an installed skill or instruction file was edited locally and no longer matches the published version, the trace still records normally and simply leaves the version link off rather than blocking the session.

## Clean tool names and pipeline separation

The OpenTelemetry normalizer collapses equivalent tool aliases (such as `bash` and `terminal` into `shell`) while preserving raw tool names in metadata. No Mistakes pipeline waits record as `no_mistakes` rather than `shell`, so long pipeline runs stop skewing shell-latency metrics.

## Automated scorers

Two scorers turn raw traces into reviewable signals:

| Scorer | What it measures |
| --- | --- |
| **Memory observe** | Whether Deja and Hindsight memory lookups returned useful context and what overhead they added. |
| **Mode radar** | Whether each Hermes or OpenCode turn matched the mode you asked for (`execution`, `scaffolding`, `diagnosis` or `support`), flagging mismatches for alignment review. |

Silent Hermes turns (`NO_REPLY`) count as no visible output and are skipped cleanly instead of failing scoring.
