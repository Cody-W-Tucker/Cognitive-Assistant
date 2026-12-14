# Next.js skills from upstream, hallmark for website design

The Next.js template no longer ships its own copy of the Next.js agent skill.
Upstream moved the skills from `vercel-labs/next-skills` into the Next.js repository (`vercel/next.js`), and `next-best-practices` is no longer published as a skill at all: its knowledge ships as the documentation bundled with the installed `next` version, which the managed block in `AGENTS.md` points agents at.
`nextjs-init` now installs the current skills with the skills CLI, so a new project starts from upstream's latest and `npx skills update` keeps them current; the template's vendored markdown and `skills-lock.json` are gone.

Website projects (the `astro` and `nextjs` templates) also get the [hallmark](https://github.com/Nutlope/hallmark) design skill, installed by their init scripts the same way.
It designs new pages against an anti-AI-slop floor; the systomic checks in `npm run lint` still gate the result.

## Apply it

1. Update the playbook input.
2. In a Next.js project, delete the stale vendored skill and its lock entry: `rm -rf .agents/skills/next-best-practices`, and remove `next-best-practices` from `skills-lock.json` (delete the lock file if that was its only entry).
3. Install the current skills, then commit `.agents/skills/` with `skills-lock.json`:
   - Next.js projects: `npx -y skills add vercel/next.js -y`
   - Astro and Next.js projects: `npx -y skills add Nutlope/hallmark --skill hallmark -y`
