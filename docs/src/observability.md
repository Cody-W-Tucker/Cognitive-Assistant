# Read traces, versions and scores

Langfuse is the native system of record for agent behavior. Cognitive-Assistant wires version attribution, clean tool names and automated scorers so every trace tells you what ran and whether it helped.

## Prompt and skill version attribution

When a prompts repository merges to its default branch, `after-merge` publishes updated instructions, bot profiles and skills to Langfuse as new production versions. Local experiment pushes publish under `dev`.

OpenCode, Pi and Hermes stamp each trace and skill load with the exact published versions the agent received. That lets you compare cost, speed and corrections before and after a prompt change.

If an installed skill or instruction file was edited locally and no longer matches the published version, the trace still records normally and simply leaves the version link off rather than blocking the session.

## Clean tool names and pipeline separation

The OpenTelemetry normalizer collapses equivalent tool aliases (such as `bash` and `terminal` into `shell`) while preserving raw tool names in metadata. No Mistakes pipeline waits record as `no_mistakes` rather than `shell`, so long pipeline runs stop skewing shell-latency metrics.

## Automated scorers

Two deterministic scorers turn raw traces into reviewable signals:

| Scorer | What it measures |
| --- | --- |
| **Memory observe** | Whether Deja and Hindsight memory lookups returned useful context and what overhead they added. |
| **Mode radar** | Whether each Hermes or OpenCode turn matched the mode you asked for (`execution`, `scaffolding`, `diagnosis` or `support`), flagging mismatches for alignment review. |

Silent Hermes turns (`NO_REPLY`) count as no visible output and are skipped cleanly instead of failing scoring.

## How it's built

- [Prompt publisher](../../langfuse/push.py)
- [OpenCode, Pi and Hermes plugins](../../langfuse/)
- [OpenTelemetry normalizer](../../harness/otel.nix)
- [Memory scorer](../../langfuse/memory.py)
- [Mode radar scorer](../../langfuse/mode_radar.py)
- [Laya classifier definitions](../../langfuse/laya-classifier.nix)
