# How the playbook is put together

Reference for someone changing the playbook: what each piece does and where it lives. Paths are relative to `playbook/`.

- `checks/rules/<language>/` holds the one copy of each starter check as an ast-grep rule, with its tests in `checks/tests/<language>/`; `metadata.lesson` names its lesson.
  A starter rule carries the playbook's taste, not a language's or framework's: it is added only when agents write the pattern (in agent-written code or in replayed agent sessions), no compiler, type checker, language linter or framework linter already reports it, nearly every match is a real fault, and no standard tool takes the stance. What a language or framework linter already checks is left to that linter, run as the template's `lint` package in its No Mistakes pipeline; a rule still in trial ships at `severity: hint` with lesson status `new` until evidence earns it an error.
- The starter rules run from the Nix store at the version a project locks, never copied in: a project commits only `checks/playbook.yml`, which names the languages whose baseline it takes (`languages`) and the rules it switched off with their reasons (`off`). A template's dev shell writes it once with `playbook-rules init <languages>`, which does nothing once it exists; `checks/rules` holds only the project's own rules and the copies it took. `playbook-lint` and `playbook-lsp` load the named baseline, minus what is off or taken, plus the project's rule directories, through a config generated per locked version (`scripts/lib/sgconfig.sh`). `metadata.playbook` records a taken copy's upstream hash, not ownership. A project with a committed `checks/sgconfig.yml` and no `checks/playbook.yml` still runs only its own copies until `playbook-rules migrate` moves it.
- `playbook-lint` runs the local tests, and a rule's snapshots when `checks/tests/__snapshots__` holds them, requires a `metadata.disabled` reason for `severity: off` and a reason for every rule `checks/playbook.yml` switches off, refuses `ast-grep-ignore` in any file a rule checks, fails on a tracked `SKILL.md` whose frontmatter is not strict YAML with a string `name` and `description`, and applies rule fixes with `--fix`.
- `playbook-rules` names the baseline (`init`, `add`), switches rules off and on (`off`, `on`), copies one in to change it (`take`), compares taken copies with the locked playbook (`status`, `diff`), records a reconciled copy (`keep`), deletes one (`drop`), and moves a project off copies (`migrate`).
- `nix/outputs.nix` builds the playbook's outputs and the repository's root `flake.nix` exposes them, with each check prefixed `playbook-`; package and check recipes in `nix/packages/` and `nix/checks/` are picked up by file name and declare their dependencies as `callPackage` arguments. Shared paths live in `nix/playbook.nix`.
  A package or check declares its inputs and paths and runs a script; bash stays out of Nix strings.
- `scripts/` holds only what ships inside the playbook tools, one script per tool, with what they share in `scripts/lib/`.
  What only runs this repository, such as a check's script or the `project` command, sits beside its `.nix` file in `nix/`.
- `nix/outputs.nix` packages the tools as `playbook-lint` (scan), `playbook-lsp` (language server) and `playbook-turn-check` (end-of-turn check). The turn check answers only whether the project still evaluates; lint, rules and reports run in the No Mistakes pipeline. It lists `.nix` files git does not track, because no evaluation can see them, and in a flake with `nixosConfigurations` it evaluates every host only when `.nix` files or `flake.lock` changed since the previous turn check, as gated by the harness, and reports the flake or any host that no longer evaluates; it evaluates with iets from the `iets` input and its tracing cache, and with `nix` for any host iets fails, so agents need not evaluate hosts themselves. Warnings, the workarounds check and builds run in the pipeline's `nix flake check`; `lib.turnCheck { pkgs; steps; }` adds a project's own compile steps after it, for code no language server checks.
- `homeManagerModules.default` (`nix/home-manager/`) wires every coding agent harness once per system through `playbook-harness`: a project's `turn-check` package runs when an agent turn ends, and its rules reach the agent through the language server while it edits. A project without `turn-check` or rules gets nothing.
  It does not add cache.numtide.com to the user's `nix.settings`: that is client configuration a multi-user daemon ignores for an untrusted user, with a warning, so the iets the turn check runs builds from source once unless the system Nix settings already carry the cache.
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
- A template adopts the playbook by taking this repository as its `playbook` input, adding `playbook-lint` to its `checks`, running `playbook-skills`, `playbook-agents init`, and `playbook-rules init <languages>` from its dev shell hook, exposing `playbook-turn-check` as `packages.turn-check`, putting `project` on its dev shell (whose `finish` runs the flake's `after-merge` package, if it has one, from the fast-forwarded primary checkout), and shipping an `AGENTS.md` and a `.no-mistakes.yaml` whose `lint` runs `nix flake check` and the language's linter; `src/astro/` is the first.
- The `lint` command in `.no-mistakes.yaml` is the check list for the rules, the skills, the lessons and every adopted path.

## Nix File Structure Pattern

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
