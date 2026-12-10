# Skill Store

Skills use this layout:

```text
workspaces/skills/<category>/<skill-name>/SKILL.md
```

The three workflow skills guide interview, situation evidence and compilation.
`persona-compile` writes exactly the profile skills declared in its
`workflow/persona-compile/references/declared-skills.md` reference. It may
remove undeclared skills in profile folders, so place hand-written skills in
purpose categories such as `core`, `workflow`, `operator`, `communication` or
`domain`.

Skills require `name`, `description`, `category`, `source_group` and
`compatibility: opencode` frontmatter, plus `## When To Use` and
`## Do Not Use` sections. The doctor validates stored skills.
