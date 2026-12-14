# NixOS configurations are their own project kind

A flake with `nixosConfigurations` is now a project kind the turn check understands: it evaluates every host when `.nix` files or the lock changed, and reports a host that no longer evaluates or has new warnings. The project's own end-of-turn steps compose through `lib.turnCheck` instead of a hand-rolled script, and the project's dev shell can become the agent's runtime through `programs.playbook.shell`.

## Apply it

1. Replace a hand-rolled `turn-check` script with the composition (this replaces step 3 of `2026-12-05-harness-module.md`). A project with no checks of its own exposes the playbook's check directly:

   ```nix
   turn-check = inputs.playbook.packages.${system}.playbook-turn-check;
   ```

   A project with checks of its own keeps them as steps:

   ```nix
   turn-check = inputs.playbook.lib.turnCheck { inherit pkgs; steps = [ <package> ]; };
   ```

   Each step exits 1 with its report on stdout when the agent must act.
2. Optionally, in the system's Home Manager configuration alongside `programs.playbook.enable`, enable the agent shell:

   ```nix
   programs.playbook.shell = true;
   ```

   Every command an agent runs then loads the project's allowed `.envrc`, or else the flake's default dev shell, so put the tools the agent needs in the default dev shell rather than in a wrapper of the project's own.
3. Run `playbook-doctor`.

## What changes for the project

- Host evaluation needs nothing in the project: in a flake with `nixosConfigurations`, the check compares each host against the upstream base and reports only what changed.
- `playbook-skills` leaves out each skill the harness already installs at the same version; nothing in the project changes for that.
- An upstream workaround a comment describes now belongs in a dated workaround (`playbook.workarounds.<name>` in a Nix project), and behaviour another component relies on belongs in an example test at the component's boundary; see the `no-comments` guide.
