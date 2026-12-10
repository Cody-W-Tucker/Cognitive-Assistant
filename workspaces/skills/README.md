# Skill Store

Skills use this layout:

```text
workspaces/skills/<category>/<skill-name>/SKILL.md
```

This is the store of shipped skills. The loop skills that operate this
repository live in `.agents/skills/`; `workflow/` here contains shipped skills
only. Generated skills are judgment calls, not a fixed declared menu.

Skills require `name`, `description`, `## When To Use` and `## Do Not Use`.
Optional `invocation: agent|human` defaults to `agent`; human-invoked skills
must disable model invocation. Optional `tool` identifies tool skills.
The doctor validates stored skills.
