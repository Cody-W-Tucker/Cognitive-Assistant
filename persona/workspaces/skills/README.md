# Skill Store

Skills use this layout:

```text
persona/workspaces/skills/<category>/<skill-name>/SKILL.md
```

This is the store of shipped skills. The `persona-interview` loop skill
lives in `.agents/skills/`; `workflow/` here contains shipped skills
only. Compile workers write `existential/`,
`operational/` and `tools/` from the current profiles and evidence, and the
blind test covers them. Any other category holds hand-maintained procedures,
such as `operator/project-dashboard`. Put a judgment about the person in the
evidence and let the compile write it; a judgment skill added by hand here is
never recompiled or tested.

Skills require `name` and a `description` that starts with "Use " and says
when to load the skill.
Optional `invocation: agent|human` defaults to `agent`; human-invoked skills
must disable model invocation. Optional `tool` identifies tool skills.
The doctor validates stored skills.
