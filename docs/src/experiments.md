# Test a fix with an experiment

When you notice an agent habit, a repeated correction or needless back-and-forth, turn that observation into one measured before-and-after experiment instead of editing instructions blindly.

## Starting and measuring a change

Describe the friction you noticed. Your agent inspects recent Langfuse traces to establish the before baseline, agrees on one concrete change with you and records the experiment in your downstream prompts repository.

After you live with the change across real sessions, ask whether it worked. Your agent compares the expected outcome, the before baseline and the actual post-change hit rate alongside the prompt versions in force.

## Seeing experiments in Langfuse

When Langfuse credentials are present, starting, checking or judging an experiment also syncs the run into Langfuse's Experiments tab with its hit-rate score. If Langfuse is unreachable, the check warns without failing your local record.

## Independent judgment

The agent that made the change never grades whether it succeeded. Judgment waits until enough real turns arrive and uses an independent review so you can keep what helped or cleanly revert what did not.

## How it's built

- [Experiment skill](../../.agents/skills/experiment/SKILL.md)
- [Experiment CLI](../../langfuse/experiment.py)
- [Harness experiment module](../../harness/experiment.nix)
