# Skill Store

Skills use this layout:

```text
persona/workspaces/skills/<category>/<skill-name>/SKILL.md
```

This is the store of shipped skills. The loop skills that operate this
repository live in `.agents/skills/`; `workflow/` here contains shipped skills
only. Generated skills are judgment calls, not a fixed declared menu.

Skills require `name` and a `description` that starts with "Use " and says
when to load the skill.
Optional `invocation: agent|human` defaults to `agent`; human-invoked skills
must disable model invocation. Optional `tool` identifies tool skills.
The doctor validates stored skills.
