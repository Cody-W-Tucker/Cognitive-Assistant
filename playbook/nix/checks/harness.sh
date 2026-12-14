set -euo pipefail

harness=$1
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp/home" XDG_STATE_HOME="$temp/state"
export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.org
export GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.org
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
export HARNESS_TEST_RUNS="$temp/runs"
mkdir -p "$HOME" "$temp/bin"
: >"$HARNESS_TEST_RUNS"

cat >"$temp/bin/nix" <<EOF
#!$BASH
echo run >>"\$HARNESS_TEST_RUNS"
case "\$HARNESS_TEST_MODE" in
  missing)
    echo "error: flake 'git+file:///repo' does not provide attribute 'packages.x86_64-linux.turn-check'" >&2
    exit 1
    ;;
  problem)
    echo "src/a.nix:1:1: no comments here"
    exit 1
    ;;
  legacy)
    echo "Claude-style report on stderr" >&2
    exit 2
    ;;
  note)
    echo "routing changed"
    exit 0
    ;;
  hang)
    exec sleep 600
    ;;
  *) exit 0 ;;
esac
EOF
chmod +x "$temp/bin/nix"
export PATH="$temp/bin:$PATH"

runs() { wc -l <"$HARNESS_TEST_RUNS" | tr -d ' '; }
expect_runs() {
  if [ "$(runs)" != "$1" ]; then
    printf 'Expected %s check runs, saw %s: %s\n' "$1" "$(runs)" "$2" >&2
    exit 1
  fi
}
expect_in() {
  if ! grep -qF -- "$1" <<<"$2"; then
    printf 'Expected %q in output: %s\n' "$1" "$2" >&2
    exit 1
  fi
}

mkdir "$temp/plain"
test -z "$("$harness" turn "$temp/plain")"
expect_runs 0 "outside git"

git init -q -b main "$temp/nonflake"
touch "$temp/nonflake/file"
test -z "$("$harness" turn "$temp/nonflake")"
expect_runs 0 "git project without a flake"

git init -q --bare -b main "$temp/origin.git"
git clone -q "$temp/origin.git" "$temp/repo" 2>/dev/null
cd "$temp/repo"
echo '{ outputs = _: { }; }' >flake.nix
git add flake.nix
git commit -qm base
git push -q origin HEAD
git remote set-head origin -a >/dev/null

HARNESS_TEST_MODE=problem
export HARNESS_TEST_MODE
test -z "$("$harness" turn)"
expect_runs 0 "clean flake seeds state without a run"

echo change >>flake.nix
HARNESS_TEST_MODE=missing
test -z "$("$harness" turn)"
expect_runs 1 "project without turn-check"

echo more >>flake.nix
HARNESS_TEST_MODE=problem
status=0
out=$("$harness" turn --hook=text) || status=$?
test "$status" -eq 1
expect_in "no comments here" "$out"
expect_runs 2 "text report"

test -z "$("$harness" turn --hook=text)"
expect_runs 2 "unchanged state is checked once"

touch new-file.nix
out=$(echo '{}' | "$harness" turn --hook=claude)
test "$(jq -r .decision <<<"$out")" = block
expect_in "no comments here" "$(jq -r .reason <<<"$out")"
expect_runs 3 "an untracked Nix file is a new state"

echo notes >>notes.txt
test -z "$("$harness" turn)"
expect_runs 3 "a non-Nix change starts no check"

echo legacy >>flake.nix
HARNESS_TEST_MODE=legacy
out=$(echo "{\"cwd\": \"$temp/repo\"}" | (cd / && "$harness" turn --hook=claude))
expect_in "Claude-style report on stderr" "$(jq -r .reason <<<"$out")"
expect_runs 4 "claude hook reads cwd from the event"

echo note >>flake.nix
HARNESS_TEST_MODE=note
out=$(echo '{}' | "$harness" turn --hook=claude)
test "$(jq -r .systemMessage <<<"$out")" = "routing changed"
expect_runs 5 "a note reaches the person"

echo stopped >>flake.nix
HARNESS_TEST_MODE=problem
test -z "$(echo '{"terminationReason": "user_abort"}' | "$harness" turn --hook=antigravity)"
expect_runs 5 "antigravity skips turns the model did not end"
out=$(echo "{\"terminationReason\": \"model_stop\", \"workspacePaths\": [\"$temp/repo\"]}" | (cd / && "$harness" turn --hook=antigravity))
test "$(jq -r .decision <<<"$out")" = continue
expect_runs 6 "antigravity answers a model stop"

echo gated >>flake.nix
test -z "$(NO_MISTAKES_GATE=1 "$harness" turn)"
expect_runs 6 "nothing runs inside a pipeline"

echo hang >>flake.nix
HARNESS_TEST_MODE=hang
PLAYBOOK_TURN_TIMEOUT=2 "$harness" turn >"$temp/hung" &
hung=$!
while [ "$(runs)" -lt 7 ]; do sleep 0.1; done
cp flake.nix "$temp/hung.nix"
echo later >>flake.nix
test -z "$("$harness" turn)"
expect_runs 7 "a turn that ends while a check runs starts none"
wait "$hung"
expect_in "did not finish within 2s" "$(cat "$temp/hung")"
cp "$temp/hung.nix" flake.nix
test -z "$(PLAYBOOK_TURN_TIMEOUT=2 "$harness" turn)"
expect_runs 7 "a state whose check was stopped is not checked again"

HARNESS_TEST_MODE=problem
touch extra.nix
git add extra.nix
out=$(echo '{}' | "$harness" turn --hook=claude)
test "$(jq -r .decision <<<"$out")" = block
expect_runs 8 "a staged Nix file runs the check"
git rm -q --cached extra.nix
rm extra.nix
out=$(echo '{}' | "$harness" turn --hook=claude)
test "$(jq -r .decision <<<"$out")" = block
expect_runs 9 "removing a staged Nix file runs the check"

if "$harness" turn --hook=bogus 2>/dev/null; then
  echo "Expected an unknown hook format to fail" >&2
  exit 1
fi
