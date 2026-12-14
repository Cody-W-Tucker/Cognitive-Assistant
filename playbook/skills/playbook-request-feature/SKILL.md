---
name: playbook-request-feature
description: Use when work in this project turned up something other projects would benefit from, such as a lesson that proved itself, a check or skill that stopped a repeated mistake, or a practice that made the work easier. Offer the person to share it with the playbook as a feature request; send nothing until they agree.
disable-model-invocation: false
---

# Request a feature

A lesson learned in one project is worth most when every project gets it.
This is how it goes home: as a feature request on the playbook's repository, for the people who run the playbook to take in.
A playbook bug is different; that goes through `playbook-report-issue`.

## When to offer

- `playbook-extract` finished a run and the person chose which of its checks to send.
- A lesson in this project's `lessons` directory reached `extracted`, or `proven` with a clear mechanism.
- This project changed or switched off one of the playbook's rules, and `playbook-rules status` shows it as `modified`, `off` or `disabled`.
- A check, skill or script written here stopped a mistake that would happen in other projects too.
- The work turned up a practice that made it noticeably easier, and nothing in it is specific to this project.

At the end of your turn, tell the person in one or two sentences what you found and why it might help everybody, and ask whether to share it.
Do nothing more unless the person agrees.

## Draft it

The request is public, so it carries the lesson and not the project.

- **Title:** `Lesson: ` and the lesson in a few words.
- **The lesson:** `when`, `notice` and `do`.
- **Origin:** what kept going wrong and what it cost, without names, clients, paths or code from this project.
- **The mechanism:** the rule and its tests, the skill, or the script, rewritten so nothing private survives, and with no code that reads this project's layout or its framework's internals; that adapter stays in the project, and the request describes the contract it plugs into.
  For a change to one of the playbook's rules, include `playbook-rules diff <id>`, which shows this project's copy against the version it came from, and say what the change catches or stops catching.
  For a rule this project switched off, include its reason from `checks/playbook.yml` (or `metadata.disabled` on a taken copy); a reason that holds everywhere is a case for changing or retiring the rule.
- **Where it belongs:** the playbook itself if it holds across kinds of work, or the template for the one kind of project it fits.
- **Version:** the playbook revision this project has locked.

Find the repository and revision in this project's `flake.lock`:

```sh
jq -r '.nodes[.nodes.root.inputs.playbook] | "\(.original.owner)/\(.original.repo) \(.locked.rev)"' flake.lock
```

## Send it

Show the person the full title and body, and send only after they agree to that text.
Search the repository's open issues for the same lesson first; if one exists, offer to add this project's case to it instead.

```sh
gh issue create --repo <owner>/<repo> --title "<title>" --body-file <file>
```

Give the person the link.
If `gh` is missing or not signed in, give them the draft and the repository instead, and stop.
