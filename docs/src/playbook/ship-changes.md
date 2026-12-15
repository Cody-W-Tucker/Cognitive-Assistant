# Check and ship a change

Your change travels in a worktree through review to a merge you approve.

## When review pauses for your answer

Review pauses when it meets a choice instead of a mistake. The agent brings the question to you in conversation, potentially before a pull request exists. The run waits for your answer.

An expired wait looks like a fault but is intended. You reattach with `project ship` and no arguments. The run continues without losing your change.

## Why a green pull request stays open

Green means the checks pass. It does not merge the change. Your approval covers the exact reviewed head.

When the pull request changes after review, the merge refuses. You review the new head before it merges. `project status` shows the head and the matching merge command.

## What your approval covers

Your approval covers the request in your words and the decisions made along the way. No Mistakes owns the review, the checks, and the pull request itself.

The shared PR gate and the weekly update pull request stay one-time opt-ins. They appear in [Enable the shared PR gate](../../../playbook/updates/2026-12-04-pr-workflow.md) and [Update flake inputs every week](../../../playbook/updates/2026-12-06-update-workflow.md).

## Changing it

| To change | File |
| --- | --- |
| Ship command | [nix/packages/project.nix](../../../playbook/nix/packages/project.nix) |
| Shared PR gate caller | [.github/workflows/pr-gate.yml](https://github.com/Cody-W-Tucker/Cognitive-Assistant/blob/main/.github/workflows/pr-gate.yml) |
| Shared update caller | [.github/workflows/update-inputs.yml](https://github.com/Cody-W-Tucker/Cognitive-Assistant/blob/main/.github/workflows/update-inputs.yml) |
