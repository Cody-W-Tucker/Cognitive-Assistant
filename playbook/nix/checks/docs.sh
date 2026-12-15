set -euo pipefail

docs=$1
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp/home"
export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.org
export GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.org
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
mkdir -p "$HOME"

git init -q -b main "$temp/demo"
cd "$temp/demo"
git remote add origin git@github.com:owner/demo.git
echo '{ }' >flake.nix

"$docs" init >"$temp/init.out"
grep -q "document:" "$temp/init.out"
grep -qx 'git-repository-url = "https://github.com/owner/demo"' docs/book.toml
grep -qx 'site-url = "/demo/"' docs/book.toml
"$docs" rules >"$temp/before"
printf '\nUse the project name Example.\n' >>docs/AGENTS.md
printf '\nUse the project name Example.\n' >>"$temp/before"
"$docs" rules >"$temp/after"
cmp "$temp/before" "$temp/after"
test -n "$(git diff --cached --name-only -- docs/book.toml)"
if "$docs" init 2>/dev/null; then
  echo "A second init must refuse to overwrite the book" >&2
  exit 1
fi

"$docs" check

printf '# Using it\n\nSee [the flake](../../flake.nix).\n' >docs/src/using-it.md
printf -- '- [Using it](using-it.md)\n' >>docs/src/SUMMARY.md
"$docs" check
mdbook build docs --dest-dir "$temp/book" 2>/dev/null
grep -q 'href="https://github.com/owner/demo/blob/main/flake.nix"' "$temp/book/using-it.html"

mkdir docs/src/part
printf '# Nested\n\nSee [the flake](../../../flake.nix) and [using it](../using-it.md).\n' >docs/src/part/nested.md
printf -- '- [Nested](part/nested.md)\n' >>docs/src/SUMMARY.md
"$docs" check
mdbook build docs --dest-dir "$temp/book" 2>/dev/null
grep -q 'href="https://github.com/owner/demo/blob/main/flake.nix"' "$temp/book/part/nested.html"
grep -q 'href="../using-it.html"' "$temp/book/part/nested.html"

printf '\nAlso [lost](../lost.md).\n' >>docs/src/part/nested.md
if "$docs" check 2>"$temp/nested.err"; then
  echo "A dead link in a nested page must fail the check" >&2
  exit 1
fi
grep -q 'part/nested.md links to missing ../lost.md' "$temp/nested.err"
sed -i '/lost/d' docs/src/part/nested.md

printf '\nAlso [gone](../../missing.nix).\n' >>docs/src/using-it.md
if "$docs" check 2>"$temp/dead.err"; then
  echo "A dead repository link must fail the check" >&2
  exit 1
fi
grep -q 'using-it.md links to missing ../../missing.nix' "$temp/dead.err"
