playbook_project_root() {
  git rev-parse --show-toplevel 2>/dev/null || pwd -P
}

playbook_cache_dir() {
  local dir=${XDG_CACHE_HOME:-${HOME:-/nonexistent}/.cache}/playbook/sgconfig
  if ! mkdir -p "$dir" 2>/dev/null || [ ! -w "$dir" ]; then
    dir=${TMPDIR:-/tmp}/playbook-sgconfig-$(id -u)
    mkdir -p "$dir"
  fi
  echo "$dir"
}

playbook_baseline_sgconfig() {
  local root=$1 cache key dir work file
  local -a baseline dirs
  mapfile -t baseline < <(baseline_rule_files)
  mapfile -t dirs < <(local_rule_dirs | while read -r file; do
    case "$file" in
      /*) echo "$file" ;;
      *) echo "$root/$file" ;;
    esac
  done)
  key=$({
    echo "$PLAYBOOK_RULES"
    printf 'baseline %s\n' "${baseline[@]}"
    printf 'local %s\n' "${dirs[@]}"
  } | sha256sum | cut -c1-16)
  cache=$(playbook_cache_dir)
  dir=$cache/$key
  if [ ! -f "$dir/sgconfig.yml" ]; then
    work=$(mktemp -d "$cache/.$key.XXXXXX")
    mkdir -p "$work/rules"
    for file in "${baseline[@]}"; do
      [ -n "$file" ] || continue
      install -Dm644 "$file" "$work/rules/${file#"$PLAYBOOK_RULES"/}"
    done
    {
      echo 'ruleDirs:'
      echo "  - $dir/rules"
      for file in "${dirs[@]}"; do
        [ -n "$file" ] && echo "  - $file"
      done
    } >"$work/sgconfig.yml"
    mv -T "$work" "$dir" 2>/dev/null || rm -rf "$work"
  fi
  echo "$dir/sgconfig.yml"
}

playbook_sgconfig() {
  local root rules config
  root=$(playbook_project_root)
  rules="$root/checks/rules"
  if [ -f "$root/checks/playbook.yml" ]; then
    (cd "$root" && playbook_baseline_sgconfig "$root")
  elif [ -f "$root/checks/sgconfig.yml" ]; then
    if [ -d "$rules" ]; then
      echo "$root/checks/sgconfig.yml"
    else
      echo "$PLAYBOOK_EMPTY_SGCONFIG"
    fi
  elif [ -z "$(rule_files "$rules")" ] || diff -rq "$rules" "$PLAYBOOK_RULES" >/dev/null 2>&1; then
    echo "$PLAYBOOK_SGCONFIG"
  else
    config=$(mktemp -t playbook-sgconfig.XXXXXX.yml)
    printf 'ruleDirs:\n  - %s\n  - %s\n' "$PLAYBOOK_RULES" "$rules" >"$config"
    echo "$config"
  fi
}

playbook_check_declaration() {
  local root=$1 status=0 file language id reason line rest
  local -A upstream_ids upstream_languages upstream_language_of local_ids declared_languages_here
  [ -f "$root/checks/playbook.yml" ] || return 0
  while read -r file; do
    [ -n "$file" ] || continue
    upstream_ids[$(rule_id "$file")]=1
    upstream_languages[$(rule_language "$file")]=1
    upstream_language_of[$(rule_id "$file")]=$(rule_language "$file")
  done < <(rule_files "$PLAYBOOK_RULES")
  while read -r file; do
    [ -n "$file" ] && local_ids[$(rule_id "$file")]=1
  done < <(cd "$root" && local_rule_files)
  while read -r language; do
    [ -n "$language" ] || continue
    if [ -z "${upstream_languages[$language]:-}" ]; then
      echo "checks/playbook.yml: the locked playbook has no rules for $language, so naming it takes nothing. Remove it, or write this project's own rules for it in checks/rules." >&2
      status=1
    fi
  done < <(cd "$root" && declared_languages)
  while read -r language; do
    [ -n "$language" ] && declared_languages_here[$language]=1
  done < <(cd "$root" && declared_languages)
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    id=${line%%$'\t'*}
    rest=${line#*$'\t'}
    hash=${rest##*$'\t'}
    reason=${rest%$'\t'*}
    [ -n "$id" ] || continue
    if [ -z "${upstream_ids[$id]:-}" ]; then
      echo "checks/playbook.yml: $id is switched off, but the locked playbook has no such rule; it was renamed or retired. Remove the line." >&2
      status=1
      if [ -n "${local_ids[$id]:-}" ]; then
        echo "checks/playbook.yml: $id is switched off, and this project also carries its own copy in checks/rules. Keep one choice: remove the line to run the copy, or delete the copy; playbook-rules drop deletes only a taken copy of the playbook's rule." >&2
        status=1
      fi
    elif [ -n "${local_ids[$id]:-}" ]; then
      echo "checks/playbook.yml: $id is switched off, and this project also carries its own copy in checks/rules. Keep one choice: remove the line to run the copy, or delete the copy; playbook-rules drop deletes only a taken copy of the playbook's rule." >&2
      status=1
    elif [ -z "${declared_languages_here[${upstream_language_of[$id]}]:-}" ]; then
      echo "checks/playbook.yml: $id is switched off, but this project does not take ${upstream_language_of[$id]}; playbook-rules add ${upstream_language_of[$id]} takes it first, or remove the line." >&2
      status=1
    elif [ -z "${reason//[[:space:]]/}" ]; then
      echo "checks/playbook.yml: $id is switched off without saying why. Give the reason this project does not want it, so the next agent and the playbook can read the choice." >&2
      status=1
    fi
  done < <(cd "$root" && declared_off)
  return "$status"
}

playbook_check_rules() {
  local root rules tests file severity reason enabled=0 config output snapshotted status=0
  root=$(playbook_project_root)
  rules="$root/checks/rules"
  tests="$root/checks/tests"
  playbook_check_declaration "$root" || status=1
  while read -r file; do
    [ -n "$file" ] || continue
    severity=$(rule_severity "$file")
    reason=$(rule_meta "$file" disabled)
    if [ "$severity" = off ] && [ -z "$reason" ]; then
      echo "${file#"$root"/}: severity off switches the rule off without saying why. Add metadata.disabled with the reason this project does not want it, so the next agent and the playbook can read the choice." >&2
      status=1
    elif [ -n "$reason" ] && [ "$severity" != off ]; then
      echo "${file#"$root"/}: metadata.disabled says the rule is off, but its severity is ${severity:-unset}. Set severity: off, or remove disabled to turn it back on." >&2
      status=1
    elif [ "$severity" != off ]; then
      enabled=1
    fi
  done < <(rule_files "$rules")
  if [ "$enabled" -eq 1 ] && [ -d "$tests" ]; then
    config=$(mktemp -t playbook-sgtest.XXXXXX.yml)
    printf 'ruleDirs:\n  - %s\ntestConfigs:\n  - testDir: %s\n' "$rules" "$tests" >"$config"
    if ! output=$(ast-grep test --skip-snapshot-tests --config "$config" 2>&1); then
      if ! grep -q 'No test cases were run' <<<"$output" || grep -q 'matched no rule' <<<"$output"; then
        printf '%s\n' "$output" >&2
        echo "A rule in checks/rules no longer passes its tests in checks/tests. Fix the rule or the cases; a test whose rule was deleted goes with it." >&2
        status=1
      fi
    fi
    snapshotted=$(find "$tests/__snapshots__" -maxdepth 1 -type f -name '*-snapshot.yml' 2>/dev/null |
      sed 's|.*/||; s/-snapshot\.yml$//; s/[][\\.^$*+?(){}|]/\\&/g' | paste -sd '|' -)
    if [ -n "$snapshotted" ] && ! output=$(ast-grep test --config "$config" --filter "^($snapshotted)$" 2>&1); then
      printf '%s\n' "$output" >&2
      echo "A rule's output no longer matches its snapshot in checks/tests/__snapshots__. Fix the rule, or, when the new output is right, update the snapshot with ast-grep test --config $config --update-all." >&2
      status=1
    fi
  fi
  return "$status"
}
