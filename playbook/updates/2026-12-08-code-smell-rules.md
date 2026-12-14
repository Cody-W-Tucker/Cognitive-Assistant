# Taste rules and native linters

The starter rules now carry only the playbook's taste, the stances no language or framework linter takes:

- `no-comments` now covers Python, Go and Elixir too.
- `no-checker-suppression` forbids silencing any checker in the code: `@ts-ignore`, `@ts-expect-error`, `eslint-disable`, `biome-ignore`, `# noqa`, `# type: ignore`, `# nosec`, `//nolint`, `# shellcheck disable=`, `# credo:disable-for-…` and the `void x` trick. A rule that is wrong for the project changes in that linter's configuration.
- `no-swallowed-errors` reports handlers that only log or return defaults; logging is not handling.
- `no-import-time-side-effects` and `require-timeouts` cover Python module setup and subprocess waits.
- `no-placeholder-stubs` and `tests-must-assert` are in trial as hints, until replayed agent sessions show whether they earn an error.

Everything a language's own linter already checks is left to that linter, which each template now runs at the end of a turn: ruff for Python, Biome for Node and Bun, golangci-lint for Go, ShellCheck for shell and Credo for Elixir. Astro and Next.js keep their `npm run lint`.

## Apply it

1. Bring in the new rules for the project's languages:

   ```sh
   nix run --inputs-from . playbook#playbook-rules -- add
   ```

   If the project's dev shell hook runs `playbook-rules init` with a fixed language list, add `python`, `go` or `elixir` to it where they apply, so a fresh clone gets the same rules.

2. Copy the linter step from the current template for the project's language: its `scripts/turn-lint.sh`, the `turn-lint` package passed to `lib.turnCheck` in `flake.nix`, the linter on the dev shell, and its configuration file (`ruff.toml`, `biome.json`, `.golangci.yml`, `.shellcheckrc` or `.credo.exs`). Adjust the configuration to the project; that file is the project's to own.
3. Run `nix run .#turn-check`. Expect findings; each says what to write instead. Fix them in the code, never with a suppression, and change a linter's configuration only with the reason beside it.
4. Commit the rules, their tests, the step and the fixes, then run `nix flake check` and `playbook-doctor`.
