# Agent Guidelines for Cognitive-Assistant

This repository holds the methods and operations for creating, evaluating and
improving how agents work; generated products live downstream (see
[README](README.md) and [STRATEGY.md](STRATEGY.md)). The documentation is one
book in `docs/src/` ([SUMMARY](docs/src/SUMMARY.md)); read `docs/AGENTS.md`
before editing a page. `playbook/AGENTS.md` covers changes under `playbook/`.

## Commands

- Enter the development shell with `nix develop`; run Cognitive-Assistant tools
  with `nix run .#<tool>` and playbook tools with
  `nix run --inputs-from . playbook#<tool>`.
- In the shell, record evidence with `python -m core evidence add`, link it from
  situations with `python -m core situation add`, and print a worker prompt with
  `python -m core card <id>`.
- Run the persona workflow from the prompts repository, or set `CA_REPO` to it.

## Invariants

- The repository runs inside an agent harness and never becomes one. The Python
  CLI is stdlib-only and makes no model calls. It reads no harness sessions;
  skills tell agents to search sessions and notes through whatever their
  harness provides, name capabilities rather than harness tools, and get no
  harness special treatment.
- The playbook product lives in `dev-templates`. This flake forwards only
  `packages.langfuse` and `packages.project` from its `playbook` input and
  provides `packages.turn-check` for its own use; do not add other product
  re-exports.
- Runtime state (the situation ledger) lives under `$CA_HOME` (default
  `$XDG_DATA_HOME/cognitive-assistant`), never in this repository. Nothing
  compiled for a person is committed here. `$CA_REPO` points the CLI at the
  person's public prompts repository, where finished artifacts are published,
  and defaults to the current directory. See
  [Workspaces](docs/src/persona/workspaces.md).
- Registered profiles are `existential` and `operational`. Each is declared in
  `persona/core/config.py` by name and paths, with shared locations in
  `persona/core/paths.py`; see
  [Profiles](docs/src/persona/layer-profiles.md).

## Code Style

Use absolute imports ordered standard library, third-party, then local; type
hints for function parameters and return values; snake_case for
functions/variables, PascalCase for classes, UPPER_CASE for constants.

## Verification

The turn check evaluates the flake when a turn ends, and the No Mistakes lint
runs `nix flake check` (`playbook-lint`, the ASCII check, Ruff and ShellCheck);
do not run them yourself to check your work. Drive the affected
[workflow scenarios](docs/src/persona/getting-started.md#verification) independently.
Report what was driven and what could not be verified. Do not load or approve `.envrc`.
Keep project decisions in `docs/src/decisions/` and operator contracts in the
corresponding `docs/src/` page.

## Playbook

Before your first edit in a session, run `nix run --inputs-from . playbook#playbook-agents -- show` and follow its output as part of this file.
It says how a change is delivered, what the checks expect, where decisions go and how work is reported.
Do not copy its text here: it comes from the playbook version this project runs, so an update brings the new text with it.
Where this file says something different about this project, this file wins.

For this repository, merge pull requests yourself at `checks-passed` without asking, after reading every commit the pipeline added, unless an `ask-user` finding is open or the person asked to review.
