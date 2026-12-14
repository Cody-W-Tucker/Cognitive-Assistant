# Verify NixOS systems

Use this reference when a project declares NixOS or Home Manager systems.

## Choose evidence by risk

| Change | Check |
| --- | --- |
| A setting, package, or documentation | Evaluate the merged option value or build the affected output. |
| A service flow, sandbox, mount, permission, timer, or listener | Test only the involved modules in a VM. |
| Desktop or user-session behavior | Test the whole host in a VM. |
| GPU, real disks or data, external APIs, or state already on a host | A VM cannot prove this. Build what can be built and say the runtime behavior was not observed on a host. |

Prefer evaluation for one setting; use a closure audit when wiring, inputs, or services may change host-wide consequences.

## Evaluate the merged configuration

The module system evaluates modules together. It does not execute imports as sequential assignments.
Search finds definitions, but only evaluation decides what a host gets.

```bash
nix eval --json ".#nixosConfigurations.<host>.config.<option>"
```

Use module-system primitives when merge semantics matter, including `lib.mkIf`, `lib.mkMerge`, `lib.mkBefore`, `lib.mkAfter`, and `lib.mkForce`.
Remember that lists and attribute sets merge according to their option types; a later-looking definition does not necessarily replace an earlier one.
Use `lib.mkDefault` for a lower-priority default and `lib.mkForce` only when overriding competing definitions is intended.
Do not read merged `config` values in top-level `let` bindings unless the evaluation rules are understood; this can create recursion or surprising laziness.
Distinguish `options` (the declared option schema) from `config` (the merged values).
Nix evaluation is lazy, so evaluating one path does not establish that unrelated parts evaluate or build.
Avoid import-from-derivation in checks unless necessary; they can build during evaluation and hide dependencies.

## Audit derivation and closure changes

Before changing wiring, inputs, or services, compare the host derivation against a baseline such as the merge base.
Use a derivation diff to explain what changed without building, then compare closures when package drift or rebuild size matters.
Where `nix-diff` and `nvd` are not on the path, run them through `nix shell nixpkgs#nix-diff nixpkgs#nvd --command ...`.

```bash
host=<host>
attr="nixosConfigurations.$host.config.system.build.toplevel"
base="git+file://$PWD?rev=$(git rev-parse <baseline>)#$attr"
old=$(nix eval --raw "$base.drvPath")
new=$(nix eval --raw ".#$attr.drvPath")
out=$(mktemp)
nix-diff --color never --skip-already-compared --squash-text-diff --context 2 "$old" "$new" > "$out"
```

Read the diff tree from its root to the leaves and check that each leaf follows from the request.
For built closure differences, build each output to a temporary path and run `nvd diff <old-path> <new-path>`.
Report the baseline, changed leaves or packages, tool exit status, and unexpected drift.

## Build a small VM lab

Write the spec before the lab: the request, the promised experience, and the tasks a user would do.
Build the smallest lab that exercises those tasks with the NixOS test driver.
Use the project's real modules or whole host configuration; add stand-ins only for things a VM cannot have, and never alter the behavior under test.

| Missing in a VM | Stand-in |
| --- | --- |
| Secrets | Define test-only secret values or paths in the lab. |
| Disks and shares | Use tmpfs at the required filesystem paths. |
| ZFS | Disable its relevant service and activation behavior in lab stubs. |
| Automounts | Use `systemd.automounts = lib.mkForce [ ];`; do not replace `systemd.mounts`. |
| GPU drivers and graphics | Use the default kernel driver with virtio-gpu and llvmpipe software rendering; claim no hardware GPU evidence. |
| Web UI | Use headless Chromium and host resolver rules pointing the test name to `127.0.0.1`. |
| Web login flow | Use Selenium with headless Chromium to drive forms, redirects, and cookies. |

Create the driver's output directory before running it, and provide stdin from `/dev/null`.
Build the driver and run it as separate steps; do not let a failed build rerun an older driver.
User-mode networking can reach the host machine, so set `virtualisation.restrictNetwork = true` and assert that the lab is talking to its own service.
Confirm that the VM runs the project's configuration, not defaults, before treating a pass as evidence.
Keep VMs small and sized only for the changed behavior.

Drive the user's tasks and inspect structured state, screenshots where relevant, and logs on failure.
Record ergonomics or friction when usability is part of the promise.
End each pass with one outcome: the docs, system, and request agree; docs and system disagree; they agree but the experience is poor; or the request cannot be met as asked.
Iterate only through configuration changes, never by fixing the running VM by hand.
Finish with a clean run of the final configuration.

Wire deterministic evaluation or builds into the flake's `checks`.
Wire VM tests into the pipeline test step when that is the project's established layer.
Report VM evidence as “tried in a VM, not observed on a host,” and state what the lab cannot prove.
