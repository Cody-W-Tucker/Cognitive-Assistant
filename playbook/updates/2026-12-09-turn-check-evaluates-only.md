# The turn check only asks whether the project still evaluates

The end-of-turn check no longer lints or reports warnings.
It lists `.nix` files git does not track, because no evaluation can see them, and in a flake with `nixosConfigurations` evaluates every host when `.nix` files or the lock changed, reporting the flake or any host that no longer evaluates.
It evaluates with iets and its cache, falling back to `nix` for a host iets cannot evaluate, so agents need not evaluate hosts themselves.
A parse error that breaks `nixosConfigurations` itself used to pass the turn silently; it is now reported with its file and line.
Everything else moved to the No Mistakes pipeline:

- `playbook-lint` runs in `nix flake check`, which the pipeline's lint runs; the language server still shows the rules while the agent edits.
- A language's own linter (Biome, Credo, golangci-lint, Ruff, shellcheck, `npm run lint`) runs in the pipeline's lint, from the template's `packages.lint` or the project's `npm run lint`.
- An integration's check runs through `playbook-integrations run` in the pipeline's lint.
- Evaluation and workaround warnings, and host builds, come from `nix flake check` in the pipeline's lint.
- The roots a change adds and the needs it leaves without a root come from `playbook-roots added`, and the pipeline's review raises each one as an ask-user finding.

`lib.turnCheck { pkgs; steps; }` stays, for a compile step no language server covers.

## Apply it

1. Update the playbook input.
2. If `flake.nix` builds `turn-check` with `lib.turnCheck` and a `turn-lint` step, rename that package to `lint`, its script `scripts/turn-lint.sh` to `scripts/lint.sh`, expose it as `packages.lint`, and set `turn-check = inputs.playbook.packages.${system}.playbook-turn-check;`.
   A project whose step only ran `npm run lint` deletes the step and its script instead.
3. Make sure the `lint` command in `.no-mistakes.yaml` runs what the turn check used to: `nix flake check`, then `nix run .#lint` or the project's own `npm run lint`.
   A project without a `.no-mistakes.yaml` takes the template's.
4. A project with a set-up integration adds `nix develop --command nix run --inputs-from . playbook#playbook-integrations -- run` to that `lint` command.
5. A flake with `nixosConfigurations` copies the `review.path_instructions` block from the nixos-vps template's `.no-mistakes.yaml`, so the review asks about every root a change adds. No Mistakes reads it from the default branch, so it takes effect once this change is merged.
6. Replace any instruction in the project's `AGENTS.md` that tells agents to run `nix flake check`, `nix eval` or a host build to check their own work: the turn check evaluates the hosts when the turn ends, and the pipeline runs the rest.
7. Run `nix run .#turn-check` on a change that touches a `.nix` file and confirm it reports only evaluation, then run `playbook-doctor`.
