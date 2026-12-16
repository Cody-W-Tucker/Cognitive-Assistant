# Get the Numtide cache from system Nix settings

The playbook Home Manager module no longer adds `cache.numtide.com` to the user's `nix.settings`.
A user `nix.conf` is client configuration, so on a machine with a multi-user Nix daemon the daemon
ignores `extra-substituters` and `extra-trusted-public-keys` for a user outside its `trusted-users`,
printing `warning: ignoring the client-specified setting ... because it is a restricted setting and
you are not a trusted user` on daemon calls.

Without the cache in system settings, the turn check's `iets` builds from source once instead of
being substituted from the cache. Evaluation correctness is unchanged: the turn check falls back
to `nix`. Nothing else changes.

## Apply it

1. Update the playbook input.
2. If you want the prebuilt `iets`, put the cache and key in the system's Nix configuration
   yourselves, in NixOS `nix.settings`:

   ```nix
   nix.settings = {
     extra-substituters = [ "https://cache.numtide.com" ];
     extra-trusted-public-keys = [ "niks3.numtide.com-1:DTx8wZduET09hRmMtKdQDxNNthLQETkc/yaX7M4qK0g=" ];
   };
   ```

   For a single-user installation, put the corresponding settings in `~/.config/nix/nix.conf` instead.
3. Rebuild or update Home Manager so the playbook's entries leave the generated user `nix.conf`,
   and confirm the cache and key with `nix show-config`.
