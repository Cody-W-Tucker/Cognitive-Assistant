The harness uses Bash with a baseline of the core utilities, Git, jq, ripgrep, `python3` and `node`. Each command also runs in the project flake's default dev shell on top of that. Do not assume project dependencies are installed outside it. The harness never loads `.envrc`. Do not approve, allow, or load it, and do not run `direnv allow` or `direnv exec`.

Set the shell tool's working directory to the project directory. If a command changes to another project directory, start a new tool call in that directory so its environment loads.

For a missing one-off tool, use `nix shell nixpkgs#<package> --command <tool>` instead of installing it globally.
