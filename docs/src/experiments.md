# Test a fix with an experiment

When you notice an agent habit, a repeated correction or needless back-and-forth, turn that observation into one measured before-and-after experiment instead of editing instructions blindly.

```mermaid
flowchart LR
    person["You"] -->|"describes the friction"| skill["Experiment skill"]
    skill -->|"searches replies and answers in"| langfuse["Langfuse traces"]
    skill -->|"agrees one change and records it"| cli["Experiment CLI"]
    cli -->|"syncs runs and hit-rate scores to"| langfuse
    person -->|"asks later whether it worked"| judge["New session"]
    judge -->|"reads records and judges"| cli
```

| Part | How it's set up now | Lives in |
| --- | --- | --- |
| Experiment skill | Finds the pattern, agrees one change, records it and waits before judging. | [SKILL.md](../../.agents/skills/experiment/SKILL.md) |
| Experiment CLI | Searches Langfuse, keeps records under `$CA_REPO/experiments` and syncs scores to Langfuse. | [experiment.py](../../langfuse/experiment.py) |
| Harness experiment module | Adds the experiment command and its records repository to downstream setup. | [experiment.nix](../../harness/experiment.nix) |

## Starting and measuring a change

Describe the friction you noticed. Your agent inspects recent Langfuse traces to establish the before baseline, agrees on one concrete change with you and records the experiment in your downstream prompts repository.

You also agree how many later exchanges to collect before judging. If that number is too small to show any difference from the baseline, starting stops and tells you the least that could work. That least assumes the trouble disappears, so choose more when you expect it only to become rarer. If the pattern already appears in every baseline exchange and should become more common, an experiment cannot start.

After you live with the change across real sessions, ask whether it worked. Your agent compares the expected outcome, the before baseline and the actual post-change hit rate alongside the prompt versions in force.

## Seeing experiments in Langfuse

When Langfuse credentials are present, starting, checking or judging an experiment also syncs the run into Langfuse's Experiments tab with its hit-rate score. If Langfuse is unreachable, the check warns without failing your local record.

## Independent judgment

The agent that made the change never grades whether it succeeded. Judgment waits until enough real turns arrive and uses an independent review so you can keep what helped or cleanly revert what did not.
