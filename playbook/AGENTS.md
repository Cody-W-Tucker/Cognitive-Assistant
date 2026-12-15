# Changing the playbook

Paths here are relative to `playbook/`. The delivery route and verification rules are in the [repository root's AGENTS.md](../AGENTS.md); in a standalone checkout, use the [starter delivery route](starter/agents/AGENTS.md#making-changes).

Before changing a tool, rule or flake output, read its entry in [docs/architecture.md](docs/architecture.md). When unsure whether a change fits, read `STRATEGY.md`.

## What belongs here

- Take a mechanism only after a project has built and proven it, and take only the part another project can use unchanged: never code that reads one project's layout or one framework's internals. Examples use neutral names such as `example`.
- Add a starter rule only when agents write the pattern, no compiler, type checker or linter already reports it, nearly every match is a real fault, and no standard tool takes the stance. A rule on trial ships at `severity: hint` with lesson status `new`.
- A change every project must act on ships a dated note in `updates/`.

## Where things go

| Change | Edit |
| --- | --- |
| Starter rule | `checks/rules/<language>/`, its test in `checks/tests/<language>/`, its lesson in `lessons/` |
| Tool projects run | A script in `scripts/`, a package in `nix/packages/`; shared code in `scripts/lib/` |
| Check or command for this repository only | A script beside its `.nix` file in `nix/` |
| Skill | `skills/<name>/`; list it in `modelInvocableSkills` in `nix/playbook.nix` only if the working agent may load it |
| Outside tool | A record in `integrations/`, a package in `nix/packages/` |
| Template | `src/<name>/flake.nix` and an entry in `nix/templates.nix`; name it and its purpose in the `project ship` intent |
| Instructions every project receives | `starter/agents/AGENTS.md` |

Packages and checks are picked up by file name.

## Conventions

- Keep bash out of Nix strings: a package declares its inputs and runs a script.
- Scripts use `writeShellApplication` with `bashOptions = [ "errexit" "pipefail" ]`.
- Format Nix with `format` from the dev shell. Name template directories in lowercase with hyphens and local variables in camelCase.
- Code carries no comments. Put a reason the repository must keep in `STRATEGY.md` or the commit message.
- Commit a template's `flake.lock` when it carries one, and no other lock files or `result` links.
- The No Mistakes `document` step writes `docs/src/` and `README.md`. Pass a docs request through the `project ship` intent; edit those pages yourself only when the person explicitly says to. Document and Review run `nix run .#playbook-docs -- rules` for the writing instructions.

## Verify a template

The pipeline checks the playbook itself. When you change a template, also build its shell from `src/<name>/`:

```bash
nix build --no-link ".#devShells.$(nix eval --raw --impure --expr builtins.currentSystem).default"
```
