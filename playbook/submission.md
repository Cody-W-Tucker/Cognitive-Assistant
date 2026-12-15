# Submit to the playbook

Find the repository and revision in this project's `flake.lock`:

```sh
jq -r '.nodes[.nodes.root.inputs.playbook] | "\(.original.owner)/\(.original.repo) \(.locked.rev)"' flake.lock
```

When the project is the playbook's own repository it has no such input; use that repository and `git rev-parse HEAD`.

Show the person the full title and body, and send only after they explicitly agree to that exact text.
Search the repository's open issues for the same problem or lesson first; if one exists, offer to add this case to it instead.

```sh
gh issue create --repo <owner>/<repo> --title "<title>" --body-file <file>
```

Give the person the issue's link.
If `gh` is missing or not signed in, give them the draft and the repository instead, and stop.
