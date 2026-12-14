set -euo pipefail

skills=$1
integrations=$2
ghost=$3
langfuse=$4
tear=$5
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp/home"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
mkdir -p "$HOME"

git init -q -b main "$temp/repo"
cd "$temp/repo"

"$skills"
if [ -e .claude/skills/ghost ]; then
  echo "the ghost skill is linked although the ghost package is not on the dev shell" >&2
  exit 1
fi

PATH="$ghost/bin:$PATH" "$skills"
for target in .agents/skills .claude/skills; do
  if [ "$(readlink "$target/ghost")" != "$ghost/share/skills/ghost" ]; then
    echo "with the ghost package on the dev shell, $target/ghost should link its skill" >&2
    exit 1
  fi
done
if ! grep -qxF /.claude/skills/ghost .git/info/exclude; then
  echo "the linked ghost skill should be excluded from Git" >&2
  exit 1
fi

"$skills"
if [ -e .claude/skills/ghost ]; then
  echo "the ghost skill should be unlinked once the package leaves the dev shell" >&2
  exit 1
fi

PATH="$langfuse/bin:$PATH" "$skills"
for target in .agents/skills .claude/skills; do
  if [ "$(readlink "$target/langfuse")" != "$langfuse/share/skills/langfuse" ]; then
    echo "with the langfuse package on the dev shell, $target/langfuse should link its skill" >&2
    exit 1
  fi
done
for target in .agents/skills .claude/skills; do
  if ! grep -qxF /$target/langfuse .git/info/exclude; then
    echo "the linked langfuse skill should be excluded from Git" >&2
    exit 1
  fi
done

"$skills"
if [ -e .claude/skills/langfuse ]; then
  echo "the langfuse skill should be unlinked once the package leaves the dev shell" >&2
  exit 1
fi

PATH="$tear/bin:$PATH" "$skills"
for target in .agents/skills .claude/skills; do
  if [ "$(readlink "$target/tear")" != "$tear/share/skills/tear" ]; then
    echo "with the tear package on the dev shell, $target/tear should link its skill" >&2
    exit 1
  fi
  if ! grep -qxF /$target/tear .git/info/exclude; then
    echo "the linked tear skill should be excluded from Git" >&2
    exit 1
  fi
done
if [ "$("$tear/bin/tear" --version)" != "tear $(basename "$tear" | sed 's/^[^-]*-tear-//')" ]; then
  echo "the tear package's CLI does not report the packaged version" >&2
  exit 1
fi

"$skills"
if [ -e .claude/skills/tear ]; then
  echo "the tear skill should be unlinked once the package leaves the dev shell" >&2
  exit 1
fi

"$integrations" run

mkdir .ghost
echo broken >.ghost/manifest.yml
if output=$("$integrations" run); then
  echo "playbook-integrations run passed although ghost is not on the dev shell" >&2
  exit 1
fi
if ! grep -q "program ghost was not found" <<<"$output"; then
  echo "playbook-integrations run did not say the program is missing:" >&2
  printf '%s\n' "$output" >&2
  exit 1
fi
rm -rf .ghost

export PATH="$ghost/bin:$PATH"
mkdir .ghost
echo broken >.ghost/manifest.yml
if output=$("$integrations" run); then
  echo "playbook-integrations run passed a ghost package whose manifest is broken" >&2
  exit 1
fi
if ! grep -q "ghost integration's ghost validate found problems" <<<"$output"; then
  echo "playbook-integrations run did not say which integration found the problem:" >&2
  printf '%s\n' "$output" >&2
  exit 1
fi

rm -rf .ghost
ghost init >/dev/null
"$integrations" run
