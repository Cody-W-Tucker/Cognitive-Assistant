# Skills System

Skills live at `workspaces/skills/<category>/<slug>/SKILL.md`. Load this
directory in the harness, or consume the flake's `lib.artifacts.skills`.
Hand-placed skills belong in purpose categories such as `workflow`, `operator`,
or `core`.

The skill documents require valid frontmatter and `When To Use` and
`Do Not Use` sections. The doctor validates the store.

## Workflow skills

- `persona-interview`: creates profile `human_profile.md` files and keeps
  resumable notes in gitignored profile data.
- `situation-compass`: gathers compass evidence and submits situation records.
- `persona-compile`: reads profiles and eligible ledger items, then compiles
  posture, SOUL, profile skills, operational tool specs and alignment spec.

The declared skills in
`workspaces/skills/workflow/persona-compile/references/declared-skills.md`
are authoritative. Compilation creates exactly those profile skills and may
remove undeclared skills from profile folders; do not hand-place skills there.
