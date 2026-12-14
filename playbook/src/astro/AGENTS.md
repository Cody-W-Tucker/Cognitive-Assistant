# Agent instructions

This project started from the playbook `astro` template.

## Checks

- `playbook-lint` runs the playbook starter checks this project takes, plus its own rules, such as no comments in TypeScript, JavaScript, Nix and shell files.
  The language server shows them while you edit, and `nix flake check` runs them in the No Mistakes lint; when it reports something, follow its message instead of working around it.
- `checks/playbook.yml` names the languages whose starter checks this project takes; they run from the locked playbook, so nothing of them is copied here.
  Switch one off with `playbook-rules off <id> <reason>`, or `take <id>` to copy it into `checks/rules` and change it there; `nix run --inputs-from . playbook#playbook-rules -- status` lists every rule and how each taken copy compares with the playbook.
- `checks/rules` holds the rules this project learned and the copies it took, with their tests in `checks/tests`; `playbook-lint` also runs the tests.
- `ast-grep-ignore` is refused in any file a rule checks; change the code so the check passes.
- `npm run lint` runs in the No Mistakes lint, not at the end of a turn.
- From a clean worktree, run `sh scripts/with-check-tools.sh setup` to install from `package-lock.json`. This does not need an approved `.envrc`. No Mistakes runs setup before Test and reuses those dependencies for lint and format.
- Run `sh scripts/with-check-tools.sh npm run lint`, `sh scripts/with-check-tools.sh npm run typecheck`, and `sh scripts/with-check-tools.sh npm run build` from the project root. A `Setup failed` message means the toolchain or dependencies failed before the check ran.

## Design rules

`npm run lint` runs [systomic](https://systomic.dev), which checks focus rings, motion, hit areas, the spacing and color scale and the rest of the design system.
ESLint runs its rules on everything under `src`, `.astro` markup included, reading `class`, `class:list` and `className` (`eslint.config.mjs`); Stylelint runs them on `.css` files and `<style>` blocks in `.astro` (`stylelint.config.mjs`).
New page design uses the [hallmark](https://github.com/Nutlope/hallmark) skill, installed by `astro-init` into `.agents/skills/hallmark`; the design checks still gate what it builds.
Shared settings live under `settings.systomic` in `eslint.config.mjs`: add a design-system package to `packages` and a global stylesheet to `stylesheets` when the project gains one.
A systomic annotation is the one comment the no-comments rule accepts, and only when every line of it is a `@systomic-` tag: the reason for a contract goes in `docs/decisions.md`, never beside the tags.
Before fixing a finding, read its rule at `https://systomic.dev/rules/<rule>.md`; when a rule disagrees with this design, tune or switch it off in `eslint.config.mjs` and record why in `docs/decisions.md`.

## Map and needs

The code is the map: `npx knip` lists files, exports and dependencies nothing uses; add it to `devDependencies` so `playbook-roots` runs it.
A root is what nothing in the project uses because its user is outside it, such as a command a person runs or an entry point another program calls.
`playbook-roots` lists what nothing calls, minus the `servedBy` names in `needs.nix`: each is dead, so delete it, or a root whose need is undeclared.
Declare a need in `needs.nix` only where someone outside the project relies on a root and the reason is not obvious: `<name> = { experience = "What its user sees, hears or does."; servedBy = [ "<the name playbook-roots shows>" ]; };`.
Verify drives a need's experience when a change touches what serves it, and a workaround that protects one names it in `keeps`.

## Decisions

Code carries no comments.
Record a decision the project must keep in `docs/decisions.md`, one entry per decision with its reason.

## Reporting

- Before you report work done, check each thing the person asked for against evidence you opened in this session.
- Before a summary or a commit, read `git status` and the full diff of every changed path, not `--stat`, and name the files you changed.
- Report a check as passed only from its exit status and its output. Do not pipe it through `head` or `tail`, which hide the status; a check still running has not passed.

## Done

A change to a page is done when it has been used in a real browser at desktop (1440) and mobile (390) widths, with keyboard focus and reduced motion.

Temporary workarounds are declared in `workarounds.nix` with a reason, upstream, reviewBy, breaks, undo and files; `nix flake check` warns with the removal steps once one is obsolete, past its review date or its probe stops reproducing.
