if ! repo=$(git rev-parse --path-format=absolute --show-toplevel --git-path info/exclude 2>/dev/null); then
  echo "playbook-skills: not in a Git repository, so the loop skills were not linked." >&2
  exit 0
fi
root=${repo%%$'\n'*}
exclude=${repo#*$'\n'}
read -ra skills <<<"$PLAYBOOK_SKILLS"
read -ra integrations <<<"$PLAYBOOK_INTEGRATION_SKILLS"

mkdir -p "${exclude%/*}"
touch "$exclude"
excluded=$'\n'$(<"$exclude")$'\n'
exclude_path() {
  if [[ "$excluded" != *$'\n'"$1"$'\n'* ]]; then
    printf '%s\n' "$1" >>"$exclude"
    excluded+=$1$'\n'
  fi
}

declare -A integration_dirs=()
for entry in "${integrations[@]}"; do
  bin=$(command -v "${entry#*:}") || continue
  dir=${bin%/*/*}/share/skills/${entry%%:*}
  if [ -d "$dir" ]; then
    integration_dirs[${entry%%:*}]=$dir
  fi
done

for target in .agents/skills .claude/skills; do
  mkdir -p "$root/$target"
  declare -A wanted=() linked=()

  pairs=()
  for skill in "${skills[@]}"; do
    skill=${skill%/}
    pairs+=("${HOME-}/$target/${skill##*/}/SKILL.md" "$skill/SKILL.md")
  done
  mapfile -t resolved < <(readlink -m -- "${pairs[@]}")
  for i in "${!skills[@]}"; do
    if [ -z "${HOME-}" ] || [ "${resolved[2 * i]}" != "${resolved[2 * i + 1]}" ]; then
      skill=${skills[i]%/}
      wanted[${skill##*/}]=$skill
    fi
  done
  for name in "${!integration_dirs[@]}"; do
    wanted[$name]=${integration_dirs[$name]}
  done

  while IFS=$'\t' read -r name destination; do
    if [ "${wanted[$name]-}" = "$destination" ]; then
      linked[$name]=yes
    elif [[ "$name" == playbook-* || "$destination" == /nix/store/*/share/skills/* ]]; then
      rm -f "$root/$target/$name"
    fi
  done < <(find -H "$root/$target" -maxdepth 1 -type l -printf '%f\t%l\n')

  exclude_path "/$target/playbook-*"
  for name in "${!wanted[@]}"; do
    if [ -z "${integration_dirs[$name]-}" ]; then
      source="playbook link"
      version="locked playbook version"
    else
      source="link to the $name integration"
      version="package on the dev shell"
      exclude_path "/$target/$name"
    fi
    [ -z "${linked[$name]-}" ] || continue
    link=$root/$target/$name
    if ! ln -sT "${wanted[$name]}" "$link" 2>/dev/null && [ "$(readlink "$link")" != "${wanted[$name]}" ]; then
      echo "playbook-skills: $target/$name is not a $source. Remove it so the skill matches the $version." >&2
      exit 1
    fi
  done
  unset wanted linked
done
