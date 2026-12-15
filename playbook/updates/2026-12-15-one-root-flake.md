# Take the playbook from the repository's root flake

The playbook no longer has a flake of its own. `github:Cody-W-Tucker/Cognitive-Assistant?dir=playbook` stops resolving at any revision after this change; a lock that already pins an older revision keeps working until it moves.
The root flake exposes the same `packages`, `lib`, `homeManagerModules`, `nixosModules`, `skills` and `templates`. Its `packages.default` is the persona CLI, so name `project` explicitly where `playbook#default` was used.

## Apply it

1. In `flake.nix`, change the input's URL and keep the input named `playbook`:

   ```nix
   playbook.url = "github:Cody-W-Tucker/Cognitive-Assistant";
   ```

   Drop `?dir=playbook` from a URL that also pins a revision, and pin one after this change.
2. If the flake also takes Cognitive-Assistant as another input, keep one copy: `cognitive-assistant.follows = "playbook";`.
3. Run `nix flake update playbook`, then `nix flake check`.
