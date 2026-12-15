set -euo pipefail

link=$1
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp/home"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
read -ra skills <<<"$PLAYBOOK_SKILLS"
installed=${skills[0]%/}
other=${skills[1]%/}
installed_name=$(basename "$installed")
other_name=$(basename "$other")

mkdir -p "$HOME/.agents/skills/$installed_name"
ln -s "$installed/SKILL.md" "$HOME/.agents/skills/$installed_name/SKILL.md"

git init -q -b main "$temp/repo"
cd "$temp/repo"
"$link"

if [ -e ".agents/skills/$installed_name" ]; then
  echo "$installed_name is installed by the harness at the same version, so the project should not link it again" >&2
  exit 1
fi
if [ "$(readlink ".claude/skills/$installed_name")" != "$installed" ]; then
  echo "$installed_name is not installed for Claude Code here, so the project should still link it there" >&2
  exit 1
fi
if [ "$(readlink ".agents/skills/$other_name")" != "$other" ]; then
  echo "$other_name is not installed by the harness, so the project should link it" >&2
  exit 1
fi

rm "$HOME/.agents/skills/$installed_name/SKILL.md"
ln -s "$other/SKILL.md" "$HOME/.agents/skills/$installed_name/SKILL.md"
"$link"
if [ "$(readlink ".agents/skills/$installed_name")" != "$installed" ]; then
  echo "a harness copy of a different version should not stop the project linking the locked one" >&2
  exit 1
fi

git init -q -b main "$temp/shared"
cd "$temp/shared"
mkdir -p .agents/skills .claude
ln -s ../.agents/skills .claude/skills
"$link"
"$link"
if [ "$(readlink ".agents/skills/$other_name")" != "$other" ]; then
  echo "a .claude/skills that links to .agents/skills should still get the skills, on every run" >&2
  exit 1
fi

git init -q -b main "$temp/parallel"
cd "$temp/parallel"
runs=()
for _ in $(seq 20); do
  "$link" &
  runs+=("$!")
done
for run in "${runs[@]}"; do
  if ! wait "$run"; then
    echo "dev shells that open at the same time should all link the skills" >&2
    exit 1
  fi
done

rm ".agents/skills/$other_name"
echo mine >".agents/skills/$other_name"
if "$link" 2>/dev/null || [ "$(cat ".agents/skills/$other_name")" != mine ]; then
  echo "a project's own file in a skill's place should stop the linking and stay as it is" >&2
  exit 1
fi
