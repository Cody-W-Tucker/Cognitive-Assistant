# Wire

A check only changes the work when it reaches the agent while it works.
Wiring connects each playbook tool to a place the agent already passes through, and every piece runs the version locked in the project's `playbook` input.

## Name the input

Every command in this skill reaches the tools as `playbook#<tool>`, which only resolves when the project's flake input is named `playbook`.
Find the input that locks the playbook before running anything:

```sh
jq -r '.nodes as $n | $n.root.inputs | to_entries[] | select((.value | type) == "string" and $n[.value].original.repo == "Cognitive-Assistant" and $n[.value].original.dir == "playbook") | .key' flake.lock
```

No output means the project has no playbook input yet; add one as below.
When it prints another name, rename that input to `playbook` in `flake.nix`, everywhere the flake refers to it, and in the lock, which keeps the locked revision:

```sh
old=<the name it printed>
jq --arg old "$old" '.nodes.root.inputs.playbook = .nodes.root.inputs[$old] | del(.nodes.root.inputs[$old]) | .nodes |= with_entries(.value.inputs |= (if . == null then . else map_values(if type == "array" and .[0] == $old then .[0] = "playbook" else . end) end))' flake.lock > flake.lock.new && mv flake.lock.new flake.lock
nix flake lock
```

`nix flake metadata` should then show `playbook` at the revision the old name had.

## Run the doctor

```sh
nix run --inputs-from . playbook#playbook-doctor
```

It checks each piece and prints one line per piece: `ok`, `fix` with why the piece matters, or `gap` for something the playbook cannot wire yet.
It also prints an `offer` line for each integration that applies and is not on the dev shell yet; offers never fail it and are handled in the Integrate step, not here.
Fix each `fix` line, then run it again, until it exits 0.
Report every `gap` line as it stands; do not write a workaround for one.

## Making the edits

The doctor says what is missing; this is how to add it to a flake you have not seen before.

- Add the input as `playbook`, with `inputs.nixpkgs.follows = "nixpkgs"`, then run `nix flake lock`.
- Reach the tools as `inputs.playbook.packages.${system}.<name>` inside the project's existing per-system helper; do not add a second one.
- The flake check is a `runCommandLocal` that changes into `${self}` and runs `playbook-lint`, then touches `$out`.
- `playbook-lint`, `playbook-lsp`, `playbook-roots` and `project` go in the default dev shell's `packages`, plus the language's map tools; `playbook-skills` runs first in its `shellHook`, then `playbook-agents init` and `playbook-rules init <languages>`.
- The end-of-turn package is `turn-check = inputs.playbook.packages.${system}.playbook-turn-check;`. It answers only whether the project still evaluates: it lists untracked `.nix` files, which no evaluation can see, and in a flake with `nixosConfigurations` evaluates every host with iets, falling back to `nix`, reporting the flake or any host that no longer evaluates. The harness runs it only when `.nix` files or the lock changed since the previous turn, so a turn that changes no Nix starts no check. Warnings, the workarounds check and builds are left to `nix flake check` in the pipeline. A project whose code no language server checks for compile errors adds the compile as a step: `turn-check = inputs.playbook.lib.turnCheck { inherit pkgs; steps = [ <package> ]; };` runs the playbook's check, then each step, each exiting 1 with its report on stdout when the agent must act.
- Lint runs in the pipeline, never at the end of a turn: the `lint` command in `.no-mistakes.yaml` runs `nix flake check`, which runs `playbook-lint`, then the language's own linter, as a template's `packages.lint` does with `nix flake check && nix run .#lint`. In a flake with `nixosConfigurations`, `review.path_instructions` for `**/*.nix` and `flake.lock` has the reviewer run `playbook-roots added` and raise each root and need it lists as an ask-user finding, as the nixos-vps template's `.no-mistakes.yaml` does.
- Nothing in the project wires a harness: the system configuration enables `programs.playbook` from the playbook's `homeManagerModules.default` once, and every harness then runs `nix run .#turn-check` when a turn ends and `playbook-lsp` while it edits.
- With `programs.playbook.shell` enabled, every command an agent runs gets the playbook's baseline runtime (Bash, the core utilities, Git, jq, ripgrep, Python and Node.js), with the flake's default dev shell loaded on top and cached per state of the flake's `.nix` files and lock. It never reads `.envrc`, so anything an agent needs belongs in the dev shell, not in `.envrc`. The dev shell carries only what this project needs beyond the baseline; do not write a runtime wrapper of the project's own.
- A Nix project with workaround probes merges `inputs.playbook.lib.workaroundProbes self.nixosConfigurations` into each system's `checks` (`//` inside `forEachSupportedSystem`). Any other flake declares workarounds in a root `workarounds.nix` and merges `inputs.playbook.lib.workaroundChecks { inherit pkgs; today = self.lastModifiedDate; workarounds = import ./workarounds.nix { inherit pkgs; }; needs = import ./needs.nix; }` the same way.
- When the project is the system configuration that enables `programs.playbook`, the harness already installs the locked skills, and `playbook-skills` leaves out each one it finds installed at the same version.
- The pipeline's lint command runs `nix flake check` and any project lint from a clean worktree, through `nix develop` with no approved `.envrc`.
- A template's `shellHook` runs `playbook-agents init` and `playbook-rules init <languages>` after `playbook-skills`. `playbook-agents init` seeds the delivery route into `AGENTS.md` once and does nothing once `## Making changes` is there; `playbook-rules init` writes `checks/playbook.yml` once, for a new project, naming the languages whose starter rules it runs from the locked playbook, and does nothing once that file (or a legacy `checks/sgconfig.yml`) exists, whatever languages it lists; the doctor asks for the calls so a fresh checkout of the template starts with both.
- `AGENTS.md` names where the project records decisions, as a `## Decisions` section such as the templates carry: code carries no comments, and a decision the project must keep goes in `docs/decisions.md`, one entry per decision with its reason. The no-comments message, the no-comments step and `playbook-extract` all send reasons there, so without it they point nowhere.
- In an existing project, use `nix run --inputs-from . playbook#playbook-rules -- add` to name the baseline for its languages, later `add <language>` for one it takes on, and `off <id> <reason>` for a rule it does not want; the languages listed to `init` change nothing there. Commit `checks/playbook.yml`; nothing of the baseline is copied in. A project that still runs `checks/sgconfig.yml` without `checks/playbook.yml` runs `playbook-rules migrate` first, which keeps its own rules and names the baseline.
- `playbook-lint` replaces a project's own `ast-grep scan`, `ast-grep test` and `ast-grep-ignore` ban. It checks that every rule switched off says why, runs the tests in `checks/tests` and, when `checks/tests/__snapshots__` exists, compares each snapshotted rule's output with its snapshot, scans with the baseline `checks/playbook.yml` names plus the project's own rule directories, and fails on an `ast-grep-ignore` in any file a rule checks and on a tracked `SKILL.md` whose frontmatter is not valid YAML with a string `name` and `description`; a rule's `ignores` and files no rule's language covers, such as prose, are outside the ban. Cite this line when a reviewer asks where a replaced check went.

## The editor

The doctor cannot see an editor.
Where the project carries editor settings, point the language server configuration at `playbook-lsp` for the languages the rules cover.
