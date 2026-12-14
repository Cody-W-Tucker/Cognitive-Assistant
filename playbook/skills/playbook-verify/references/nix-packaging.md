# Verify Nix packages

Use this reference when the change packages software or alters its build.

## Prove the package

Define the behavior the package must support and a focused check that demonstrates it.
When behavior, dependencies, or build assumptions are uncertain, prototype in a temporary Nix environment and scratch directory first.
Prefer the project's locked inputs so the experiment matches the intended package set.
Keep the successful focused check and replay it against the built package; a scratch experiment does not prove a sandboxed build, and a successful build does not prove runtime behavior.

```bash
nix build .#<package>
```

Validate the affected consumers after the package passes its focused check.
Evaluate their merged values or exercise their behavior as appropriate.
Report what passed and what remains unverified.

## Keep build inputs reproducible

For npm packages, preserve the lockfile used to resolve dependencies and the `npmDepsHash`.
Update the source hash and dependency hash when the source or lockfile changes.
Check whether the package needs an npm build step, a particular Node.js version, or runtime environment variables.
Test optional platform-specific dependencies on the platforms the package claims to support.

For Python packages, identify the declared build system, runtime dependencies, optional extras, and any separate package root.
Check that required dependencies are packaged; relax a version constraint or omit an unavailable dependency only after establishing that this is safe for the intended use.
Keep an import check or focused test for the installed module, and include test-only dependencies only when those tests run.

For Rust packages, vendor Cargo dependencies with a fixed `cargoHash`.
When dependency declarations change, update the hash and build again.
Include required native build tools and libraries, then test the installed executable or library behavior.

Do not treat a disabled upstream test suite as evidence that the required behavior works.
Use the focused check that matches the package's promised use, and make any deliberately untested behavior explicit.
