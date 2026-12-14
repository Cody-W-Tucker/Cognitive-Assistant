# playbook-lint checks every SKILL.md's frontmatter

`playbook-lint` now fails on a git-tracked `SKILL.md` whose frontmatter is missing, is not valid strict YAML, or lacks a string `name` and `description`.
Lenient harnesses load such a skill, so a project can carry one without knowing; strict parsers and skill registries reject it.

## Apply it

1. Update the playbook input.
2. Run `playbook-lint`.
3. Fix each file it names. An unquoted value that contains `: ` is the usual cause: quote the value.
