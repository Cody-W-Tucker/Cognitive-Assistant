This is a minimal environment. Do not assume system-wide installations of languages or external tools.

If the project has a flake dev shell, run project commands with `nix develop --command <command>` unless the project documents a different entry point. Do not use or approve `.envrc`.

If a command fails due to a missing tool, retry using `nix shell` with the appropriate package.
Do NOT use `nix shell` for standard Unix utilities that are typically available (e.g., bash, coreutils, grep, sed, awk, git).

Examples:
- Python: nix shell nixpkgs#python3 --command python script.py
- Node: nix shell nixpkgs#nodejs --command node script.js
