# Put the Numtide cache in Nix settings

Template flakes no longer declare `cache.numtide.com` in `nixConfig`.
A flake's `nixConfig` is a request from untrusted code.
`extra-substituters` and `extra-trusted-public-keys` are restricted settings that Nix ignores for users outside the daemon's `trusted-users`, printing `warning: ignoring the client-specified setting ... because it is a restricted setting and you are not a trusted user`.

The playbook Home Manager module adds the cache to `nix.settings` when Home Manager has a `nix.package`.
Otherwise, declare it in NixOS `nix.settings` or, for a single-user installation, `~/.config/nix/nix.conf`.
Without the cache, the turn check's `iets` Rust evaluator from `github:numtide/iets` builds from source once instead of being substituted from the cache.
Evaluation correctness is unchanged: the turn check falls back to `nix`.

## Apply it

1. Update the playbook input.
2. Delete this block from the project's `flake.nix`:

   ```nix
   nixConfig = {
     extra-substituters = [ "https://cache.numtide.com" ];
     extra-trusted-public-keys = [
       "niks3.numtide.com-1:DTx8wZduET09hRmMtKdQDxNNthLQETkc/yaX7M4qK0g="
     ];
   };
   ```

3. Ensure the cache and key are in the system's Nix configuration through the playbook Home Manager module or NixOS `nix.settings`:

   ```nix
   nix.settings = {
     extra-substituters = [ "https://cache.numtide.com" ];
     extra-trusted-public-keys = [ "niks3.numtide.com-1:DTx8wZduET09hRmMtKdQDxNNthLQETkc/yaX7M4qK0g=" ];
   };
   ```

   For a single-user installation, put the corresponding settings in `~/.config/nix/nix.conf` instead.
4. Confirm the cache and key with `nix show-config`.
