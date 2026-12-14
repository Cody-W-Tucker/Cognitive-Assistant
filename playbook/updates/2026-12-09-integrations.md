# Integrations, starting with ghost on trial

The playbook now integrates outside tools that give the loop a place it lacks.
Each has a record in `integrations/`; `playbook-integrations list` shows them with their status, and every one starts on `trial` until a project's use settles or retires it.

The first is ghost (`@design-intelligence/ghost`), offered to projects whose `package.json` depends on Astro or Next.js.
It keeps a website's brand and voice decisions in `.ghost/` as guidance the agent gathers and pulls only when a task needs it, so Evaluate and Extract put that judgment there instead of in `AGENTS.md`.

- `playbook-doctor` prints an `offer` line for each integration that applies and is not on the dev shell; offers never fail it.
- `playbook-bootstrap` has a fifth step, Integrate, which asks the person, wires what they take, and hands its setup to a new session.
- `playbook-skills` links an integration's skill while its package is on the dev shell, and unlinks it after.
- The end-of-turn check runs `ghost validate` once `.ghost/manifest.yml` exists.

## Apply it

1. Update the playbook input.
2. Run `nix run --inputs-from . playbook#playbook-doctor`. If it offers ghost and the person wants it, add `inputs.playbook.packages.${system}.ghost` to the default dev shell's `packages`; do not run `npx ghost skill install`, because `playbook-skills` links the skill at the packaged version.
3. Set ghost up in a new session with the ghost skill and the brand's own material, as the doctor's note says.
