# Design rules run in lint and at the end of every turn

The `astro` and `nextjs` templates now check the design system with [systomic](https://systomic.dev): focus rings, motion, hit areas, the spacing and color scale, and the contracts components declare.
`npm run lint` runs it, and the project's turn check runs `npm run lint`, so an agent's turn fails on a systomic error, an ESLint error or a Stylelint error anywhere in the project.
The whole project is linted each turn because a contract declared in one file is checked at call sites in others.
Warnings never fail a turn; they show in `npm run lint` and in the pipeline's lint step.

A systomic annotation is now the one comment `no-comments` accepts in TypeScript, TSX and JavaScript, and only when every line of it is a `@systomic-allow`, `@systomic-disallow`, `@systomic-parts`, `@systomic-inside` or `@systomic-overlay` tag.

## Apply it

1. Take the rule change: `nix run --inputs-from . playbook#playbook-rules -- update --since <old playbook revision>`, or `take` the `no-comments-typescript`, `no-comments-tsx` and `no-comments-javascript` rules with their tests.
2. Install the tools with the project's package manager: `systomic` and `stylelint` as dev dependencies, plus `postcss-html` in an Astro project and `oxlint` in any other.
3. Wire systomic in:
   - An Astro project runs it through ESLint, which reads `.astro` markup; Oxlint reads only an `.astro` file's frontmatter. Copy the `eslint.config.mjs` and `stylelint.config.mjs` that `src/astro/scripts/astro-init.sh` writes, keeping the project's own ESLint rules, and set `lint` to `eslint . && stylelint "src/**/*.{css,astro}" --allow-empty-input`.
   - Any other project runs it through Oxlint. Copy the `.oxlintrc.json` and `stylelint.config.mjs` that `src/nextjs/scripts/nextjs-init.sh` writes, and run `oxlint && stylelint "src/**/*.css" --allow-empty-input` after the project's own lint in `lint`.
4. Point `settings.systomic` at the project: `alias` for its import alias, `stylesheets` for its global stylesheets, and `packages` for its design-system packages, empty when it has none so large libraries such as icon sets are not parsed.
5. Add the turn-check step: copy `scripts/turn-lint.sh` from the template and expose it as a step, as the template's `flake.nix` does:

   ```nix
   turn-check = inputs.playbook.lib.turnCheck {
     inherit pkgs;
     steps = [ turn-lint ];
   };
   ```

6. Copy the template's "Design rules" section into the project's `AGENTS.md`.
   A Next.js project without a `.no-mistakes.yaml` also takes the template's pipeline: `.no-mistakes.yaml`, `scripts/with-check-tools.sh`, the `check` dev shell, a `typecheck` script (`tsc --noEmit`) and the "Checks" section of `AGENTS.md`.
   Comments create-next-app left in `eslint.config.mjs` and `next.config.*` fail `no-comments`; delete them.
7. Run `npm run lint`. Fix the errors it reports, then decide each kind of warning: fix it, or tune or switch the rule off in the lint config and record why where the project records decisions.

## What changes for the project

- A component's contract goes in its annotation, so call sites are checked against it; the reason for the contract goes where the project records decisions, never beside the tags.
- In OpenCode, the built-in ESLint and Oxlint language servers start when the project depends on them, so `.ts` and `.tsx` files can show systomic findings while the agent edits. `.astro` markup and stylesheets are checked at the end of the turn.
