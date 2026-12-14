# Workarounds carry their own removal steps

A workaround entry now says how to remove itself.
It gains `undo`, the exact edit that removes it, and `files`, the other files it changes, and every warning and failing probe repeats them with what breaks and the steps to take.
A `probe` is now just the program that reproduces the breakage; the playbook builds its check, and `lib.workaroundProbe` is gone.
Any flake, in any language, can track workarounds with `lib.workaroundChecks`, and the turn check reports new workaround warnings in flakes that have a `workarounds` check.

## Apply it

1. Add `undo` to every `playbook.workarounds` entry, naming what to delete or restore in which file.
2. Where a workaround changes files besides the one that declares the entry, such as a script, list them in `files`.
3. Replace each `probe = inputs.playbook.lib.workaroundProbe { ... }` with `probe = <the program that exits 0 while it still breaks, 1 once it does not>`.
4. In a flake without the module system, create a root `workarounds.nix` (`{ pkgs, ... }: { <name> = { reason; upstream; reviewBy; breaks; undo; files; }; }`) and merge `inputs.playbook.lib.workaroundChecks { inherit pkgs; today = self.lastModifiedDate; workarounds = import ./workarounds.nix { inherit pkgs; }; }` into each system's `checks`.
5. Run `playbook-doctor`.
