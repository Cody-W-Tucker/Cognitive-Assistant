set -euo pipefail

check=$1
with_note=$2
with_failure=$3
with_iets=$4
roots=$5
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp/home" XDG_STATE_HOME="$temp/state"
export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.org
export GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.org
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
export TURN_TEST_RUNS="$temp/runs"
mkdir -p "$HOME" "$temp/bin"
: >"$TURN_TEST_RUNS"

cat >"$temp/bin/nix" <<STUB
#!$BASH
args="\$*"
case "\$args" in
  *"--apply builtins.attrNames"*)
    [ "\${TURN_TEST_MODE-}" != plain ] || { echo "error: flake 'git+file:///repo' does not provide attribute 'nixosConfigurations'" >&2; exit 1; }
    [ "\${TURN_TEST_MODE-}" != unparsable ] || { echo "error: syntax error, unexpected ',' at /nix/store/00000000000000000000000000000000-source/modules/a.nix:1:30" >&2; exit 1; }
    if [ "\${TURN_TEST_MODE-}" = roots ]; then echo '["good","newhost"]'; else echo '["good","bad"]'; fi
    ;;
  *"flake metadata"*)
    echo '{"path":"/nix/store/00000000000000000000000000000000-source"}'
    ;;
  *'nixosConfigurations."good" --apply'*)
    case "\$args" in
      *"git+file://"*"?rev="*)
        echo '{"roots":1,"unserved":[],"lost":[],"names":["services.old"]}'
        ;;
      *)
        echo '{"roots":2,"unserved":[{"root":"services.old","at":["host.nix"]},{"root":"services.new","at":["modules/new.nix"]}],"lost":[{"need":"remote","missing":"services.gone"}],"names":["services.old","services.new"]}'
        ;;
    esac
    ;;
  *'nixosConfigurations."newhost" --apply'*)
    case "\$args" in
      *"git+file://"*"?rev="*)
        exit 1
        ;;
      *)
        echo '{"roots":1,"unserved":[{"root":"services.fresh","at":["hosts/new.nix"]}],"lost":[],"names":["services.fresh"]}'
        ;;
    esac
    ;;
  *drvPath*)
    echo "\$args" >>"\$TURN_TEST_RUNS"
    case "\$args" in
      *"git+file://"*"?rev="*)
        echo "evaluation warning: old warning" >&2
        echo /nix/store/base
        ;;
      *'"good"'*)
        [ "\${TURN_TEST_MODE-}" != roots ] || { echo /nix/store/good; exit 0; }
        echo "evaluation warning: old warning" >&2
        echo "evaluation warning: new warning" >&2
        echo /nix/store/good
        ;;
      *'"bad"'*)
        echo "error: the bad host broke" >&2
        exit 1
        ;;
    esac
    ;;
  *) exit 1 ;;
esac
STUB
chmod +x "$temp/bin/nix"
export PATH="$temp/bin:$PATH"

runs() { wc -l <"$TURN_TEST_RUNS" | tr -d ' '; }
fail() {
  printf '%s\n' "$1" >&2
  exit 1
}

git init -q --bare -b main "$temp/origin.git"
git clone -q "$temp/origin.git" "$temp/repo" 2>/dev/null
cd "$temp/repo"
echo '{ outputs = _: { }; }' >flake.nix
echo '{ }' >host.nix
git add flake.nix host.nix
git commit -qm base
git push -q origin HEAD
git remote set-head origin -a >/dev/null

status=0
out=$("$check") || status=$?
[ "$status" -eq 1 ] || fail "an invoked turn check should evaluate hosts even when unchanged since the last turn (status $status): $out"
grep -q "bad no longer evaluates" <<<"$out" || fail "the broken host should be named: $out"

echo '{ enable = true; }' >host.nix
status=0
out=$("$check") || status=$?
[ "$status" -eq 1 ] || fail "a broken host should fail the turn (status $status): $out"
grep -q "bad no longer evaluates" <<<"$out" || fail "the broken host should be named: $out"
grep -q "the bad host broke" <<<"$out" || fail "the evaluation error should be shown: $out"
if grep -q "good" <<<"$out"; then fail "a host that evaluates should not be reported: $out"; fi
if grep -q "warning" <<<"$out"; then fail "warnings belong to the pipeline, not the turn check: $out"; fi
if grep -q "?rev=" "$TURN_TEST_RUNS"; then fail "the merge base should not be evaluated"; fi

status=0
out=$(TURN_TEST_MODE=unparsable "$check") || status=$?
[ "$status" -eq 1 ] || fail "a flake whose hosts cannot be listed should fail the turn (status $status): $out"
grep -q "nixosConfigurations no longer evaluate" <<<"$out" || fail "the broken flake should be reported: $out"
grep -q "modules/a.nix:1:30" <<<"$out" || fail "the parse error and its place should be shown: $out"

echo '{ }' >notes.txt
echo '{ }' >extra.nix
status=0
out=$(TURN_TEST_MODE=plain "$check") || status=$?
[ "$status" -eq 1 ] || fail "an untracked .nix file should fail the turn (status $status): $out"
grep -q "extra.nix" <<<"$out" || fail "the untracked .nix file should be named: $out"
if grep -q "notes.txt" <<<"$out"; then fail "only untracked .nix files should be listed: $out"; fi
rm extra.nix notes.txt

TURN_TEST_MODE=plain "$check" >/dev/null || fail "a flake without nixosConfigurations should pass"

status=0
out=$(TURN_TEST_MODE=plain "$with_note") || status=$?
[ "$status" -eq 0 ] || fail "a step's note should not fail the turn: $out"
[ "$out" = "routing changed" ] || fail "the step's note should be printed: $out"

status=0
out=$(TURN_TEST_MODE=plain "$with_failure") || status=$?
[ "$status" -eq 1 ] || fail "a failing step should fail the turn"
grep -q "step found a problem" <<<"$out" || fail "the failing step's report should be printed: $out"
grep -q "routing changed" <<<"$out" || fail "every step should run: $out"

status=0
out=$(TURN_TEST_MODE=roots "$check") || status=$?
[ "$status" -eq 0 ] || fail "a change that adds roots should pass the turn (status $status): $out"
if grep -q "Roots this change adds" <<<"$out"; then fail "roots belong to the pipeline's review, not the turn check: $out"; fi

status=0
out=$(TURN_TEST_MODE=roots "$roots" added) || status=$?
[ "$status" -eq 0 ] || fail "roots no need explains are a report, not a failure (status $status): $out"
grep -q "Roots this change adds that no need explains" <<<"$out" || fail "new roots should be reported: $out"
grep -q "good: services.new (modules/new.nix)" <<<"$out" || fail "the new root and where it is declared should be named: $out"
if grep -q "services.old" <<<"$out"; then fail "a root the base already had is not new: $out"; fi
grep -q 'good: `remote` named services.gone' <<<"$out" || fail "a need that lost its root should be reported: $out"
grep -q "newhost: services.fresh (hosts/new.nix)" <<<"$out" || fail "a brand-new host's roots should be reported: $out"

cat >"$temp/bin/iets-stub" <<STUB
#!$BASH
echo "\$*" >>"\$TURN_TEST_IETS_RUNS"
case "\$*" in
  *'"good"'*)
    echo /nix/store/good
    ;;
  *)
    echo "error: iets cannot evaluate this" >&2
    exit 1
    ;;
esac
STUB
chmod +x "$temp/bin/iets-stub"
export TURN_TEST_IETS="$temp/bin/iets-stub" TURN_TEST_IETS_RUNS="$temp/iets-runs"
: >"$TURN_TEST_IETS_RUNS"
before=$(runs)
status=0
out=$("$with_iets") || status=$?
[ "$status" -eq 1 ] || fail "with iets, a broken host should still fail the turn (status $status): $out"
grep -q "the bad host broke" <<<"$out" || fail "a host iets cannot evaluate should be reported from nix: $out"
if grep -q "iets cannot evaluate" <<<"$out"; then fail "iets's own error should give way to nix's: $out"; fi
[ "$(runs)" -eq $((before + 1)) ] || fail "nix should evaluate only the host iets could not"
if grep -q -- "--no-tracing-cache" "$TURN_TEST_IETS_RUNS"; then fail "iets should keep its tracing cache"; fi
