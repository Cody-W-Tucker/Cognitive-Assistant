---
name: playbook-workarounds
description: Use when you pin a version, patch a package, permit an insecure package, force an option or otherwise work around something broken upstream in any flake project, or when a build warns that a playbook workaround is obsolete or past its review date.
disable-model-invocation: false
---

# Dated workarounds

A workaround outlives its cause unless something says when to look again.
In a project that imports the playbook's `nixosModules.workarounds` or `homeManagerModules.workarounds`, every temporary workaround declares a `playbook.workarounds.<name>` entry beside the code it changes, and every build warns once the entry is obsolete or past its review date.
The entry is the reminder; nothing else records the workaround in the source.

## The entry

```nix
playbook.workarounds.<name> = {
  reason = "What is broken upstream, and the binding or option the workaround sits on.";
  upstream = "https://github.com/<owner>/<repo>/issues/<n>";
  reviewBy = "YYYY-MM-DD";
  breaks = "What goes wrong without it, as the person or consumer meets it.";
  undo = "The exact edit that removes it, naming what to delete or restore in which file.";
  files = [ "<other files it changes>" ];
  keeps = "<the need it protects>";
  obsolete = <predicate>;
  probe = <optional program>;
};
```

- **`reason`**: what is broken, and the binding or option the workaround changes.
- **`upstream`**: the issue, pull request or commit that tracks the fix.
- **`reviewBy`**: a concrete date, never "when upstream fixes it". Builds warn once `playbook.today`, the project's last commit date, reaches it.
- **`breaks`**: what goes wrong without the workaround, in the terms of whoever meets it. This marks the spot as unnatural on purpose, and it is what a probe reproduces.
- **`undo`**: the exact edit that removes the workaround, naming what to delete or restore in which file. Every warning repeats it, so write it for someone who has not seen the workaround.
- **`files`**: files the workaround changes besides the one that declares the entry, such as a script or a source file in another language.
- **`keeps`**: the `playbook.needs` entry the workaround protects, the experience someone relies on that would break without it. The removal steps then drive that need instead of a scenario nobody named, and a build warns while the need is undeclared. Leave it unset when what breaks is not something a person or program outside the project relies on.
- **`obsolete`**: true once the workaround is no longer needed; builds then warn to remove it before the review date. Leave it at the default `false` only when no reliable signal exists, and say why in `reason`.

Names are unique per host and per user, so two copies of one workaround get two names.
Record the investigation behind a workaround where the project keeps its decisions, not in a comment.

## What needs an entry

Needs one: `permittedInsecurePackages` entries, version pins, temporary `mkForce` overrides, patches awaiting upstream, fallback packages.

Needs none: permanent configuration, such as standard service options, feature-based package selection, module imports, `stateVersion` and networking.

## The predicate

A predicate observes what the consumer actually selected, never a generic `pkgs.<name>.version`: a generic package does not prove the consumer uses that derivation.
The one exception is a workaround that replaces a package: there the signal is the package it replaces, the one the consumer would get without the workaround, never the replacement the consumer now runs, which is new enough by construction.
Read the consumer's own inputs or output: the upstream derivation you override, the service's package option, its `nativeBuildInputs`, the generated unit text, or the flake input the host actually uses.
A disabled consumer must not make `obsolete` true, because its dependencies cannot be observed.

Do not read a fetched source during evaluation (`builtins.readFile "${src}/..."`); that is import-from-derivation.
When a patch uses `--replace-fail`, the build already fails once the patched text disappears; say so in `reason`.

### Version threshold

The consumer runs unstable because of this workaround, so the predicate reads the stable package it replaces.

```nix
playbook.workarounds.example-unstable = {
  reason = "Stable ships example ${pkgs.example.version}, but its data was migrated by 2.0, so services.example.package tracks unstable.";
  upstream = "https://github.com/NixOS/nixpkgs/issues/<n>";
  reviewBy = "2027-02-27";
  obsolete = lib.versionAtLeast pkgs.example.version "2.0";
};
```

### The upstream derivation

```nix
playbook.workarounds.example-tool-sqlite = {
  reason = "example-tool's package omits SQLite, so the override adds it to buildInputs.";
  upstream = "https://github.com/<owner>/example-tool/issues/<n>";
  reviewBy = "2027-02-27";
  obsolete = lib.any (dep: lib.getName dep == "sqlite") (upstreamExampleTool.buildInputs or [ ]);
};
```

### An insecure-package exception

```nix
playbook.workarounds.example-pnpm = {
  reason = "example builds with pnpm-9.15.9, so it is in permittedInsecurePackages.";
  upstream = "https://github.com/<owner>/example/issues/<n>";
  reviewBy = "2027-01-15";
  obsolete =
    config.services.example.enable
    && !builtins.any (dep: (dep.name or "") == "pnpm-9.15.9") (
      config.services.example.package.nativeBuildInputs or [ ]
    );
};
```

## The probe

A workaround is the one place a test belongs: it answers whether the workaround is still needed.
A probe is the program that reproduces `breaks` without the workaround: it exits 0 while it still breaks and 1 once it no longer does.

```nix
probe = <package or script that exits 0 while it still breaks, 1 once it no longer does>;
```

The playbook builds the probe check from the entry.
Any other exit status means the probe itself failed and says so, rather than reporting the fix.
`checks = forEachSupportedSystem ({ ... }: { ... } // inputs.playbook.lib.workaroundProbes self.nixosConfigurations);` merges every host's and user's probes into each system's checks, so `nix flake check` fails the day upstream fixes it.
Add a probe when the breakage can be reproduced in a build sandbox without the running system; otherwise `obsolete` and `reviewBy` carry it.

## Outside the module system

Any flake, in any language, declares workarounds in a root `workarounds.nix` and merges the checks:

```nix
{ pkgs, ... }:
{
  <name> = {
    reason = "...";
    upstream = "...";
    reviewBy = "YYYY-MM-DD";
    breaks = "...";
    undo = "Delete the patch step in scripts/build.py and restore the upstream call.";
    files = [ "scripts/build.py" ];
  };
}
```

```nix
checks = forEachSupportedSystem (
  { pkgs, ... }:
  { }
  // inputs.playbook.lib.workaroundChecks {
    inherit pkgs;
    today = self.lastModifiedDate;
    workarounds = import ./workarounds.nix { inherit pkgs; };
  }
);
```

`files` points at the code that carries the workaround, in whatever language it is written.
The result holds `workarounds`, which carries the warnings, and one `workaround-<name>` check per entry with a `probe`.

For a single value, `inputs.playbook.lib.workaround { name; reason; upstream; reviewBy; today; breaks ? null; undo ? null; files ? [ ]; obsolete ? false; } value` returns it with the same warnings.

## When a build warns

- **Obsolete, or its probe fails because the breakage no longer reproduces:** the warning names the files, what breaks without it and the removal steps. Do them, delete the entry, then drive the need it `keeps`, or the scenario that broke when it keeps none, and record that its user still has it.
- **Past its review date:** read the upstream link. Remove the workaround if it is fixed; otherwise set a new `reviewBy` and add what you learned to `reason`.

## Before you commit a workaround

- The entry sits in the same module as the workaround.
- `reason` names the binding or option; `upstream`, `reviewBy`, `breaks` and `undo` are set, and `files` lists every other file it changes.
- `obsolete` is a consumer-scoped predicate where a reliable signal exists, and it evaluates to `false` today on every host or user that has the workaround.
