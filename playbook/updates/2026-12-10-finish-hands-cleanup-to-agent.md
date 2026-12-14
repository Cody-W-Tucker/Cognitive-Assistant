# project finish leaves the worktree to the agent

`project finish` still merges only the reviewed head and fast-forwards the primary checkout, but it no longer removes the PR's worktree and branch itself.
Its proof that a worktree held nothing the PR lacked failed whenever No Mistakes had rebased the branch, and the cleanup never ran when `finish` was started from the primary checkout, so worktrees were left behind with no word about it.
Now, if a local worktree still holds the PR's branch, `finish` prints the commands that remove both, and the agent runs them once it has checked the worktree holds nothing the PR lacks, asking the person if it does.

## Apply it

1. Update the playbook input so the installed `project` command prints the cleanup step.
2. If the project kept the seeded `## Making changes` section in `AGENTS.md`, take the last sentence of its pull request bullet from `starter/agents/AGENTS.md`, which says the agent removes the worktree and branch after `finish`.
3. Remove worktrees and branches earlier merges left behind, after checking each one's pull request is merged: `gh pr list --state merged --head <branch>`, then `git worktree remove <path>` and `git branch -D <branch>`.
