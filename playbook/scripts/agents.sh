usage() {
  cat <<'EOF'
Usage: playbook-agents init

init  Add the playbook's shared instructions to AGENTS.md once: the
      route for delivering a change through project start, ship and
      finish. Does nothing once "## Making changes" is there.
EOF
}

agents_error() {
  printf 'playbook-agents: %s\n' "$*" >&2
  exit 1
}

agents_init() {
  local root file tmp
  [ -n "${PLAYBOOK_AGENTS-}" ] && [ -f "$PLAYBOOK_AGENTS" ] ||
    agents_error "PLAYBOOK_AGENTS is not set; run the packaged playbook-agents."
  root=$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)
  file=$root/AGENTS.md
  if [ -f "$file" ] && grep -qxF '## Making changes' "$file"; then
    printf 'AGENTS.md already carries the playbook instructions.\n'
    return 0
  fi
  [ -f "$file" ] || : >"$file"
  tmp=$(mktemp "$file.XXXXXX")
  if grep -qxF '## Reporting' "$file"; then
    awk -v block="$PLAYBOOK_AGENTS" '
      !placed && $0 == "## Reporting" {
        while ((getline line < block) > 0) print line
        close(block)
        print ""
        placed = 1
      }
      { print }
    ' "$file" >"$tmp"
  else
    {
      if [ -s "$file" ]; then
        cat "$file"
        [ -z "$(tail -c 1 "$file")" ] || printf '\n'
        printf '\n'
      fi
      cat "$PLAYBOOK_AGENTS"
    } >"$tmp"
  fi
  mv "$tmp" "$file"
  printf 'Added the playbook instructions to %s.\n' "$file"
}

[ $# -ge 1 ] || {
  usage
  exit 1
}

case "$1" in
  init) agents_init ;;
  *)
    usage
    exit 1
    ;;
esac
