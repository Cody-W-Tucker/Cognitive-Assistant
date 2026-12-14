playbook_skill_files() {
  if [ "$(git rev-parse --is-inside-work-tree 2>/dev/null)" = true ]; then
    git ls-files -z -- "$@"
  else
    find "$@" \( -type f -o -type l \) -print0
  fi | grep -zE '(^|/)SKILL\.md$' || true
}

playbook_skill_frontmatter() {
  local file=$1 header parsed line
  if ! header=$(awk '{ sub(/\r$/, "") }
      NR == 1 { if ($0 != "---") exit; print; next }
      /^---[ \t]*$/ { closed = 1; exit }
      { print }
      END { exit !closed }' "$file"); then
    echo "$file:1: this skill has no frontmatter. Open the file with a --- line, then name and description, then a closing --- line, or harnesses and skill registries cannot tell what the skill is." >&2
    return 1
  elif ! parsed=$(yq --header-preprocess=false -o=json '.' <<<"$header" 2>&1); then
    line=1
    if [[ $parsed =~ line\ ([0-9]+) ]]; then
      line=${BASH_REMATCH[1]}
    elif [[ $parsed =~ L([0-9]+)\.C ]]; then
      line=${BASH_REMATCH[1]}
    fi
    echo "$file:$line: the frontmatter is not valid YAML (${parsed##*: }). A harness may still load it, but strict parsers and skill registries reject the skill. Quote the value, as in description: \"Use when: ...\"." >&2
    return 1
  elif ! jq -e 'type == "object" and (.name | type) == "string" and (.description | type) == "string"' <<<"$parsed" >/dev/null; then
    echo "$file:1: the frontmatter must be a mapping with a string name and a string description, which a harness shows before it loads the skill. Add the missing key, or quote a value YAML reads as something other than a string." >&2
    return 1
  fi
  printf '%s\n' "$parsed"
}

playbook_check_skills() {
  local file status=0
  while IFS= read -r -d '' file; do
    file=${file#./}
    [ -f "$file" ] || continue
    if [ -L "$file" ] && [[ $(readlink -f -- "$file") == /nix/store/* ]]; then
      continue
    fi
    playbook_skill_frontmatter "$file" >/dev/null || status=1
  done < <(playbook_skill_files "$@")
  return "$status"
}
