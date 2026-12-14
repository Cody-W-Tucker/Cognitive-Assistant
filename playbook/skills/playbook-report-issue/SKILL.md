---
name: playbook-report-issue
description: Use when the playbook itself got in the way during this work, such as a check firing on correct code, a message that sent you the wrong way, the doctor or a skill being wrong, or wiring that broke. Offer the person to file it as an issue on the playbook's repository; send nothing until they agree.
disable-model-invocation: false
---

# Report an issue

The playbook improves from what goes wrong where it is used.
When it gets in the way of the work, that is a signal the next evaluation needs, and an issue on the playbook's repository is how it gets there.
This is for what the playbook got wrong; something new worth sharing goes through `playbook-request-feature`.

## When to offer

Offer when the playbook, not the project, caused the friction:

- A check fired on code that was right, or missed code that was wrong.
- A check's message led you to a workaround instead of the fix.
- `playbook-doctor`, `playbook-lint`, the turn check or a playbook skill failed, or said something untrue about this project.
- Wiring the playbook in needed a step no guide covered.

Do not offer for the project's own bugs, or for a check doing its job on code that needed changing.

At the end of your turn, say in one or two sentences what you noticed, and ask whether to file it.
Do nothing more unless the person agrees.

## Draft it

The issue is public, so it carries the problem and not the project.

- **Title:** what the playbook did wrong, in one line.
- **What happened:** the check, tool or skill, what it did, and what was right instead, with the smallest example that shows it, rewritten so no project code, names, paths, clients or secrets survive.
- **Why it matters:** what it cost the work, such as a wrong fix, a workaround or lost time.
- **Version:** the playbook revision this project has locked.

Find the repository and revision in this project's `flake.lock`:

```sh
jq -r '.nodes[.nodes.root.inputs.playbook] | "\(.original.owner)/\(.original.repo) \(.locked.rev)"' flake.lock
```

## Send it

Show the person the full title and body, and send only after they agree to that text.
Search the repository's open issues for the same problem first; if one exists, offer to add this case to it instead.

```sh
gh issue create --repo <owner>/<repo> --title "<title>" --body-file <file>
```

Give the person the issue's link.
If `gh` is missing or not signed in, give them the draft and the repository instead, and stop.
