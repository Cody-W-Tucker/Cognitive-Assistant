# AGENTS.md - Development Guide for the playbook

This document provides guidance for AI agents working on the Nix flake templates repository.

## Playbook

`STRATEGY.md` holds the vision: this repository is growing from dev shells into the playbook, a starter template of deterministic checks and verification pipelines plus the skills that run the loop.
If you are unsure whether a change fits, read it.
A mechanism learned in one project is built and proven in that project first; the playbook takes only the part another project can use unchanged, never code that reads one project's layout or one framework's internals, and its examples use neutral names such as `example`, never one project's services or hosts.

- `checks/rules/<language>/` holds the one copy of each starter check as an ast-grep rule, with its tests in `checks/tests/<language>/`; `metadata.lesson` names its lesson.
  A starter rule carries the playbook's taste, not a language's or framework's: it is added only when agents write the pattern (in agent-written code or in replayed agent sessions), no compiler, type checker, language linter or framework linter already reports it, nearly every match is a real fault, and no standard tool takes the stance. What a language or framework linter already checks is left to that linter, run as the template's `lint` package in its No Mistakes pipeline; a rule still in trial ships at `severity: hint` with lesson status `new` until evidence earns it an error.
- The starter rules run from the Nix store at the version a project locks, never copied in: a project commits only `checks/playbook.yml`, which names the languages whose baseline it takes (`languages`) and the rules it switched off with their reasons (`off`). A template's dev shell writes it once with `playbook-rules init <languages>`, which does nothing once it exists; `checks/rules` holds only the project's own rules and the copies it took. `playbook-lint` and `playbook-lsp` load the named baseline, minus what is off or taken, plus the project's rule directories, through a config generated per locked version (`scripts/lib/sgconfig.sh`). `metadata.playbook` records a taken copy's upstream hash, not ownership. A project with a committed `checks/sgconfig.yml` and no `checks/playbook.yml` still runs only its own copies until `playbook-rules migrate` moves it.
- `playbook-lint` runs the local tests, and a rule's snapshots when `checks/tests/__snapshots__` holds them, requires a `metadata.disabled` reason for `severity: off` and a reason for every rule `checks/playbook.yml` switches off, refuses `ast-grep-ignore` in any file a rule checks, fails on a tracked `SKILL.md` whose frontmatter is not strict YAML with a string `name` and `description`, and applies rule fixes with `--fix`.
- `playbook-rules` names the baseline (`init`, `add`), switches rules off and on (`off`, `on`), copies one in to change it (`take`), compares taken copies with the locked playbook (`status`, `diff`), records a reconciled copy (`keep`), deletes one (`drop`), and moves a project off copies (`migrate`).
- `flake.nix` only wires outputs; package and check recipes in `nix/packages/` and `nix/checks/` are picked up by file name and declare their dependencies as `callPackage` arguments. Shared paths live in `nix/playbook.nix`.
  A package or check declares its inputs and paths and runs a script; bash stays out of Nix strings.
- `scripts/` holds only what ships inside the playbook tools, one script per tool, with what they share in `scripts/lib/`.
  What only runs this repository, such as a check's script or the `project` command, sits beside its `.nix` file in `nix/`.
- The root flake packages the tools as `playbook-lint` (scan), `playbook-lsp` (language server) and `playbook-turn-check` (end-of-turn check). The turn check answers only whether the project still evaluates; lint, rules and reports run in the No Mistakes pipeline. It lists `.nix` files git does not track, because no evaluation can see them, and in a flake with `nixosConfigurations` it evaluates every host only when `.nix` files or `flake.lock` changed since the previous turn check, as gated by the harness, and reports the flake or any host that no longer evaluates; it evaluates with iets from the `iets` input and its tracing cache, and with `nix` for any host iets fails, so agents need not evaluate hosts themselves. Warnings, the workarounds check and builds run in the pipeline's `nix flake check`; `lib.turnCheck { pkgs; steps; }` adds a project's own compile steps after it, for code no language server checks.
- `homeManagerModules.default` (`nix/home-manager/`) wires every coding agent harness once per system through `playbook-harness`: a project's `turn-check` package runs when an agent turn ends, and its rules reach the agent through the language server while it edits. A project without `turn-check` or rules gets nothing.
  It adds cache.numtide.com to the user's `nix.settings` when Home Manager has a `nix.package`, so the iets the turn check runs comes prebuilt wherever the Nix daemon accepts that setting.
  It also installs `no-mistakes`, the pipeline `project ship` submits to, and `backpass`, which proposes instruction edits from past sessions, and exposes `programs.playbook.skills` (the playbook's skills plus `no-mistakes` and `vision`) for the harness configuration to install.
  `no-mistakes` comes from the `llm-agents` input; `backpass`, `acpx` and `lavish-axi` are packaged in `nix/packages/` with their npm lock files beside them.
  With `programs.playbook.shell`, the harnesses also run every command through `playbook-agent-shell`, which puts the playbook's baseline runtime on `PATH` and loads the project flake's default dev shell on top, never its `.envrc`, cached from `nix print-dev-env` per state of the flake's `.nix` files and lock, so a project's dev shell carries only what the project adds.
- `nix/workarounds.nix` gives Nix projects dated workarounds: `nixosModules.workarounds` and `homeManagerModules.workarounds` declare `playbook.workarounds.<name>` and warn on every build once one is obsolete or past its review date, and `lib.workaround` does the same for a single value outside the module system.
  An entry says what `breaks` without it and may carry `keeps` (the need it protects), `undo` (the exact removal edit), `files` (other files it changes) and a `probe` (a program that exits 0 while the breakage reproduces), whose check builds only while it does; every warning carries the files and removal steps. `lib.workaroundProbes` turns every host's probes into flake checks, and `lib.workaroundChecks` does the same for any flake from a root `workarounds.nix`. A probe is the one kind of test the playbook asks for: everything else is proven by driving the user's scenario (`playbook-verify`), and bootstrap's tests step accounts for the rest.
- `nix/needs.nix` declares `playbook.needs.<name>` (`nixosModules.needs`, `homeManagerModules.needs`, and brought in by the workarounds module): why a root is there, as the experience someone outside the project relies on and the roots that serve it; outside the module system a root `needs.nix` holds them and `lib.workaroundChecks` takes them as `needs`.
  A need's `at` lists locations, as the report prints them, whose roots serve it without `servedBy`, and `partOf` names its whole; `playbook-roots needs [NAME]` prints them as a tree (`nix/needs-tree.jq`).
  `playbook-roots` lists the roots no need explains: for every host and Home Manager user from evaluation through `nix/roots.nix`, and in code from the dead-code tool on the dev shell for Python, Go and JavaScript (other languages' map tools are run by hand), minus the roots its needs cover. `playbook-roots added` lists the roots a change adds and the needs it leaves without a root, and the pipeline's review raises each as an ask-user finding through `review.path_instructions`. Each template's dev shell carries its language's map tools and `playbook-roots`.
- `integrations/` holds one JSON record per integration: an outside tool packaged in `nix/packages/` because it gives the loop a place it lacks, with what it serves and `holds`, when a project is offered it (`applies`), its program, skill, and, when it runs its own check, its `ready` path and `check`, and its status, `trial` until a project's use settles or retires it. `playbook-integrations` lists and checks them; the doctor offers each one that applies and is not on the dev shell, bootstrap's Integrate step wires the ones the person takes and hands their setup to a new session, `playbook-skills` links an integration's skill while its package is on the dev shell, and `playbook-integrations run`, in the project's No Mistakes lint, runs its `check` once its `ready` path exists.
- `.github/workflows/pr-gate.yml`, `update-inputs.yml` and `docs.yml` are reusable workflows a project calls at a pinned commit; `project pr-workflow`, `project update-workflow` and `project docs-workflow` print the callers.
- `playbook-docs init` seeds `starter/docs` once and prints `starter/no-mistakes-docs.yaml` for the pipeline. `playbook-docs rules` combines the locked `starter/docs-writing.md` with the project's `docs/AGENTS.md`. `playbook-docs check` builds the book and fails on a dead link. `playbook-agents init` inserts `starter/agents/AGENTS.md` into the project's `AGENTS.md` once, so the delivery route is written in one place and every template's dev shell hook carries it.
- `playbook-doctor` reports which playbook pieces a project has wired in and how its rule copies compare, and `playbook-fit` which lessons cover its languages; both read `scripts/lib/languages.sh` and `scripts/lib/rules.sh`.
- `playbook-replay` runs the code agents wrote in this project's Claude Code, Codex and OpenCode sessions through its active rules, and counts per rule how often they wrote the pattern and then corrected it, as evidence for Evaluate.
- `lessons/` holds one JSON record per lesson, with its origin and status; `playbook-lessons` lists and checks them, here and in a project's own `lessons`.
- `playbook-comments` inventories every comment into a ledger, with the project's own rules loaded the same way, and verifies each comment has an outcome, and each moved one a `where` that resolves and the `kept` words that `show` prints.
- A change every project must act on ships a dated note in `updates/`, which `playbook-update` applies.
- `skills/` holds the loop skills: `playbook-evaluate`, `playbook-extract`, `playbook-bootstrap` and `playbook-verify`.
  `playbook-coherence` reads a project's rules together, the playbook's included, and finds the ones that cannot all hold, point nowhere, state facts the project no longer has, or serve no clause of the vision.
  `playbook-bootstrap` wires, fits and clears comments by the guides in its `references`, and `playbook-update` moves a project to a newer version; `playbook-bootstrap/rules` links to `checks/rules` so the lessons travel with it.
  `playbook-report-issue` (bugs) and `playbook-request-feature` (lessons worth spreading) are the skills the working agent may load itself, listed in `modelInvocableSkills` in `nix/playbook.nix`: each offers to file an issue on the playbook and sends only after the person agrees.
  `playbook-workarounds` is the third: how to declare a dated workaround for `nix/workarounds.nix` and what to do when a build warns about one.
  The flake exports them as `skills.<name>` for a harness configuration, and `playbook-skills` links the locked version into a project's `.agents/skills` and `.claude/skills`, leaving out a skill the harness already installs at the same version.
- A template adopts the playbook by taking this repo as its `playbook` input, adding `playbook-lint` to its `checks`, running `playbook-skills`, `playbook-agents init`, and `playbook-rules init <languages>` from its dev shell hook, exposing `playbook-turn-check` as `packages.turn-check`, putting `project` on its dev shell (whose `finish` runs the flake's `after-merge` package, if it has one, from the fast-forwarded primary checkout), and shipping an `AGENTS.md` and a `.no-mistakes.yaml` whose `lint` runs `nix flake check` and the language's linter; `src/astro/` is the first.
- The `lint` command in `.no-mistakes.yaml` is the check list for the rules, the skills, the lessons and every adopted path.

## Repository Overview

This repository contains ready-made Nix flake templates for development environments. Each template lives in its own directory under `src/` (e.g., `src/python/` or `src/go/`) with a `flake.nix` file defining the dev shell.

## Making changes

The No Mistakes `document` step writes `docs/src/` and the reader-facing README. Read pages for expected behavior. For a docs request, pass the user's intent through `project ship`; edit pages yourself only when the person explicitly tells you to. Document and Review must run `nix run .#playbook-docs -- rules` for the full writing instructions.

Pick the route before writing any repository file. No explicit direct-to-main authorization means the pull request route, and its worktree is created before the first write.

- **Pull request (default):** `project start <branch>` creates a worktree from the latest default branch. Do every edit and commit there, never in the primary checkout, because `project ship` refuses to run in it. Submit the committed branch with `project ship "<what the person asked for>"`, or `project ship --intent-file <path>` when the intent needs a paragraph: the request in the person's words plus the decisions made along the way. No Mistakes owns the review, the checks and the PR; an expired wait is not a failure, so reattach with `project ship` and no arguments. Bring every `ask-user` finding back to the person and share the PR link at `checks-passed`. `project status` prints the PR's head, the commits the pipeline added, and the finish command for that head. Merge only when they authorize it: `project finish <PR-number> <full reviewed head SHA>` squash-merges that exact head and fast-forwards the primary checkout; then remove the PR's worktree and branch as it says, once they hold nothing the PR lacks, and ask the person if they do.
- **Direct to the default branch:** only when the person says so. Run the project's lint before committing, and do not push; the person runs whatever update or deploy comes next.

## Build, Lint, and Test Commands

### Enter the Development Environment

```bash
nix develop
# OR if you have direnv:
direnv allow
```

### Available Commands (within nix develop)

| Command | Description |
|---------|-------------|
| `build` | Build all template dev shells (`devShells.${SYSTEM}.default` for each template) |
| `check` | Run `nix flake check --all-systems --no-build` on all templates |
| `format` | Format all `*.nix` files using nixfmt |
| `check-formatting` | Verify all nix files are properly formatted |

`nix flake update` needs to be ran if nixpkgs version in flake.lock is over 30 days old/

### Testing a Single Template

To build/test a specific template:

```bash
cd src/<template-name>/  # e.g., cd src/go/
nix build ".#devShells.${SYSTEM}.default"
# Or just:
nix develop  # to enter the shell directly
```

Replace `${SYSTEM}` with your system (e.g., `x86_64-linux`).

### Checking All Templates

From the repository root, including in clean worktrees with no approved `.envrc`:

```bash
nix develop . --command check
```

The playbook rule, lint, and formatting builds above also run without direnv or a dev shell.

## Code Style Guidelines

### Nix Code Formatting

- **Formatter**: Use `nixfmt` (standard Nix formatter)
- **Indentation**: 2 spaces (no tabs)
- **Line endings**: LF only
- **Charset**: UTF-8
- **Trailing whitespace**: Trimmed
- **Final newline**: Always insert final newline

These are enforced by `.editorconfig`.

### Nix File Structure Pattern

All template `flake.nix` files should follow this structure:

```nix
{
  description = "A Nix-flake-based {Language} development environment";

  inputs.nixpkgs.url = "https://flakehub.com/f/NixOS/nixpkgs/0.1";

  outputs = { self, ... }@inputs:
    let
      supportedSystems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forEachSupportedSystem = f:
        inputs.nixpkgs.lib.genAttrs supportedSystems (system:
          f {
            pkgs = import inputs.nixpkgs { inherit system; };
          });
    in {
      devShells = forEachSupportedSystem ({ pkgs }: {
        default = pkgs.mkShellNoCC {
          packages = with pkgs; [ /* packages here */ ];
        };
      });
    };
}
```

### Naming Conventions

- **Template directories**: lowercase, hyphenated where needed (e.g., `src/nixos-vps/`)
- **Description format**: "A Nix-flake-based {Language} development environment"
- **Variables**: camelCase for local variables (e.g., `forEachSupportedSystem`)
- **System attributes**: verbatim from supportedSystems list

### Input Sources

- Default nixpkgs: `https://flakehub.com/f/NixOS/nixpkgs/0.1`

### Adding a New Template

1. Create a directory under `src/` with `flake.nix` following the standard pattern
2. Add entry to `nix/templates.nix`:
   ```nix
   mylang = {
     path = ../src/mylang;
     description = "MyLang development environment";
   };
   ```
3. Include the template's name and purpose in the intent for the `document` step.
4. Run `check` and `build` to verify

### Comment Style

Code carries no comments; `playbook-lint` reports any it finds in Nix, shell, Python, Go, Elixir, TypeScript and JavaScript files.
A reason the repo must keep goes in `STRATEGY.md` or the commit message.

### Error Handling

- Use `writeShellApplication` with `bashOptions = [ "errexit" "pipefail" ]` for scripts
- Scripts should fail fast on errors

### Git Conventions

- Each template that carries a lock commits its `flake.lock`; no other lock files
- Templates should not commit `result` symlinks
- `.direnv/` directories are gitignored

## Pre-commit Checklist

Before submitting changes:

1. Run `format` to ensure proper formatting
2. Run `check-formatting` to verify
3. Run `check` to validate all flakes
4. Run `build` to ensure all templates build successfully
5. Verify the template you're modifying works: `cd src/<template>/ && nix develop`

## Template-Specific Notes

- **python**: Uses virtual environment with version pinning (see `version` variable)
- **node**: Includes npm, pnpm and yarn

## Resources

- [NixOS/nixpkgs manual](https://nixos.org/manual/nixpkgs/stable/)
- [FlakeHub](https://flakehub.com) - for input sources
- [nixfmt](https://github.com/serokell/nixfmt) - code formatter
