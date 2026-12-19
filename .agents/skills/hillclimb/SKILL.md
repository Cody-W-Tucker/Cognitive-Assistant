---
name: hillclimb
description: Use when optimizing a prompt, skill, or harness instruction offline against a frozen replay benchmark with held-out validation, hard trajectory gates, and a spend cap before releasing a winning patch.
---

# Hillclimb

Run offline counterfactual optimization with `auto-hillclimb` when a prompt, skill, or instruction change can be replayed against a frozen benchmark before shipping.

## When to use `hillclimb` vs `experiment`

| Tool | Role | When to use |
| --- | --- | --- |
| `hillclimb` (`auto-hillclimb`) | Offline counterfactual proving ground | You have replayable cases and want to search over candidate prompt or skill patches under a frozen split, noise floor, trajectory gates, and spend cap. |
| `experiment` | Live observational before/after in Langfuse | The behavior depends on real day-to-day sessions and must be measured after shipping. |

Langfuse remains the single system of record for live traces, prompt versions, and post-release measurement. `auto-hillclimb` is an optional offline runner and does not replace Langfuse.

`benchmark: env_spec` is excluded from the Nix package because its `verifiers` dependency is unpackaged there, so it refuses on first use. Prefer harness targets judged by a deterministic `code_check`, or by Langfuse judging, instead.

## Proving-ground discipline

1. **Confine live targets before searching.** On Linux, and anywhere without `sandbox-exec`, `sandbox: auto` (the default) and `sandbox: none` run a live hermes, pi, or openclaw child unconfined with the user's rights: it can read and write anywhere and reach any network, with nothing printed to say so. Never start a live climb that way. Use a container target where the target provides one (hermes: `runs_in: container`), or declare `sandbox: seatbelt` so each run fails instead of running unconfined. Offline replay and fake benchmarks spawn no live agent and are not affected.
2. **Freeze the split before searching.** Separate `search` cases from `held_out` cases and do not tune on `held_out`.
3. **Read the noise floor first.** Compare `base` against `base-repeat` so candidate gains are judged against run-to-run variance, not single-run noise.
4. **Enforce hard trajectory gates.** Reject candidates that regress required invariants, tool constraints, or safety checks regardless of aggregate score.
5. **Cap spend.** Set an explicit budget cap before starting a climb and stop when it is reached.
6. **Release by human review.** Inspect the winning patch and its `held_out` result, then release approved prompt or skill changes through the normal `prompts` repository workflow so Langfuse tracks the new version.
