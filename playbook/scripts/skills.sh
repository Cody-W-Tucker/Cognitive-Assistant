if ! root=$(git rev-parse --show-toplevel 2>/dev/null); then
  echo "playbook-skills: not in a Git repository, so the loop skills were not linked." >&2
  exit 0
fi
read -ra skills <<<"$PLAYBOOK_SKILLS"
exclude=$(git -C "$root" rev-parse --path-format=absolute --git-path info/exclude)
mkdir -p "$(dirname "$exclude")"
touch "$exclude"
for target in .agents/skills .claude/skills; do
  mkdir -p "$root/$target"
  find -H "$root/$target" -maxdepth 1 -type l -name 'playbook-*' -delete
  for skill in "${skills[@]}"; do
    name=$(basename "$skill")
    if [ -n "${HOME-}" ] && [ "$(readlink -f "$HOME/$target/$name/SKILL.md" 2>/dev/null)" = "$(readlink -f "${skill%/}/SKILL.md")" ]; then
      continue
    fi
    if [ -e "$root/$target/$name" ]; then
      echo "playbook-skills: $target/$name is not a playbook link. Remove it so the skill matches the locked playbook version." >&2
      exit 1
    fi
    ln -s "${skill%/}" "$root/$target/$name"
  done
  if ! grep -qxF "/$target/playbook-*" "$exclude"; then
    printf '/%s/playbook-*\n' "$target" >>"$exclude"
  fi
  while IFS= read -r file; do
    name=$(integration_field "$file" skill)
    [ -n "$name" ] || continue
    link="$root/$target/$name"
    if [ -L "$link" ] && [[ "$(readlink "$link")" == /nix/store/* ]]; then
      rm "$link"
    fi
    skill=$(integration_skill_dir "$file") || continue
    if [ -e "$link" ]; then
      echo "playbook-skills: $target/$name is not a link to the $name integration. Remove it so the skill matches the package on the dev shell." >&2
      exit 1
    fi
    ln -s "$skill" "$link"
    if ! grep -qxF "/$target/$name" "$exclude"; then
      printf '/%s/%s\n' "$target" "$name" >>"$exclude"
    fi
  done < <(integration_files)
  active=""
  while IFS= read -r file; do
    skill=$(integration_field "$file" skill)
    [ -n "$skill" ] && active+="$skill"$'\n'
  done < <(integration_files)
  for link in "$root/$target"/*; do
    [ -L "$link" ] || continue
    case "$(readlink "$link")" in
      /nix/store/*/share/skills/*) ;;
      *) continue ;;
    esac
    name=$(basename "$link")
    grep -qxF "$name" <<<"$active" || rm "$link"
  done
done
