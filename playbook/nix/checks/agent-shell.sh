set -euo pipefail

shell=$1
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp/home" XDG_CONFIG_HOME="$temp/config" XDG_DATA_HOME="$temp/data" XDG_CACHE_HOME="$temp/cache"
export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.org
export GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.org
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
export SHELL_TEST_RUNS="$temp/runs"
unset DIRENV_DIFF NO_MISTAKES_GATE
mkdir -p "$HOME" "$temp/bin" "$temp/keep"
: >"$SHELL_TEST_RUNS"

cat >"$temp/bin/nix" <<STUB
#!$BASH
[ "\$1" = print-dev-env ] || exit 1
echo run >>"\$SHELL_TEST_RUNS"
[ "\${SHELL_TEST_MODE-}" != broken ] || exit 1
cat <<'ENV'
export FROM_DEV_SHELL=yes
PATH="/dev-shell/bin\${PATH:+:\$PATH}"
export NIX_BUILD_TOP="\$(mktemp -d)"
export TMPDIR="\$NIX_BUILD_TOP"
ENV
STUB
chmod +x "$temp/bin/nix"
export PATH="$temp/bin:$PATH"

runs() { wc -l <"$SHELL_TEST_RUNS" | tr -d ' '; }
expect() {
  if [ "$2" != "$3" ]; then
    printf 'Expected %q, saw %q: %s\n' "$2" "$3" "$1" >&2
    exit 1
  fi
}

expect "--version passes through for shell detection" yes "$("$shell" --version | grep -q 'GNU bash' && echo yes)"

mkdir "$temp/plain"
cd "$temp/plain"
expect "outside git the command runs as is" "plain:" "$("$shell" -c 'echo "plain:${FROM_DEV_SHELL-}"')"
expect "the baseline runtime is on PATH everywhere" yes "$("$shell" -c 'command -v jq >/dev/null && python3 -c "print(\"yes\")"')"

git init -q -b main "$temp/nonflake"
cd "$temp/nonflake"
expect "a git project without a flake gets no dev shell" "plain:" "$("$shell" -c 'echo "plain:${FROM_DEV_SHELL-}"')"
expect "nothing evaluated without a flake" 0 "$(runs)"

git init -q -b main "$temp/repo"
cd "$temp/repo"
echo '{ outputs = _: { }; }' >flake.nix
git add flake.nix
git commit -qm base
expect "the flake's dev shell loads" yes "$("$shell" -c 'echo "$FROM_DEV_SHELL"')"
expect "the dev shell's PATH comes first" /dev-shell/bin "$("$shell" -c 'echo "${PATH%%:*}"')"
expect "the baseline runtime stays under the dev shell" yes "$("$shell" -c 'command -v rg >/dev/null && echo yes')"
expect "the environment is cached" 1 "$(runs)"

export TMPDIR="$temp/keep"
expect "the agent keeps its own TMPDIR" "$temp/keep" "$("$shell" -c 'echo "$TMPDIR"')"
expect "no build directory is left behind" "" "$(ls -A "$temp/keep")"
expect "arguments reach the command" "a b" "$("$shell" -c 'echo "$1 $2"' _ a b)"

echo '{ outputs = _: { devShells = { }; }; }' >flake.nix
"$shell" -c true
expect "a changed .nix file loads the dev shell again" 2 "$(runs)"

echo '{ outputs = _: { }; broken = true; }' >flake.nix
export SHELL_TEST_MODE=broken
expect "a flake without a dev shell runs the command as is" "plain:" "$("$shell" -c 'echo "plain:${FROM_DEV_SHELL-}"')"
"$shell" -c true
expect "a missing dev shell is remembered" 3 "$(runs)"
unset SHELL_TEST_MODE
git checkout -q flake.nix

printf 'touch %q\nexport FROM_ENVRC=yes\n' "$temp/envrc-ran" >.envrc
expect "an .envrc is ignored and the dev shell loads" "ran:yes:" "$("$shell" -c 'echo "ran:$FROM_DEV_SHELL:${FROM_ENVRC-}"')"
expect "the .envrc is never evaluated" no "$([ -e "$temp/envrc-ran" ] && echo yes || echo no)"
(. ./.envrc)
expect "evaluating the .envrc leaves the marker" yes "$([ -e "$temp/envrc-ran" ] && echo yes || echo no)"
