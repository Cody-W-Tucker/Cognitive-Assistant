# Opt into a manual

A manual gives your project's users a published book. No template seeds one.

## When your request becomes a page

Your request becomes a page in the `document` step. Other agents read the pages for expected behavior and leave the writing to that step. When you tell your agent to edit a page itself, it does, by the same rules.

Only a change your users will notice, or an explicit request for docs, needs a page. You describe what your users will see and do. The page records that experience. Procedures stay in skills, not in the book.

A `docs/` directory that already holds pages stays untouched by seeding.

## What you can read before the merge

A pull request that touches the book builds it to check the links. A dead link fails the check before it merges. You read the changed Markdown in the pull request itself. No built preview ships with the run; the published book updates after the merge.

The writing standard lives in the locked playbook. Your project instructions live in `docs/AGENTS.md`.

## When the published book changes

The `main` branch publishes the book. Merged pages appear there. GitHub Pages serves the new pages after the publish run.

## Changing it

| To change | File |
| --- | --- |
| Shared writing standard | [starter/docs-writing.md](../../../playbook/starter/docs-writing.md) |
| Project instructions | [docs/AGENTS.md](../../../docs/AGENTS.md) |
| Seed and check commands | [scripts/docs.sh](../../../playbook/scripts/docs.sh) |
