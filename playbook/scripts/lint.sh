fix=()
if [ "${1:-}" = --fix ]; then
  fix=(--update-all)
  shift
fi
if [ "$#" -eq 0 ]; then
  set -- .
fi
status=0
playbook_check_rules || status=$?
playbook_check_skills "$@" || status=1
inspect=$(mktemp -t playbook-inspect.XXXXXX)
ast-grep scan --inspect entity --config "$(playbook_sgconfig)" "${fix[@]}" "$@" 2>"$inspect" || status=$?
grep -v '^sg: ' "$inspect" >&2 || true
mapfile -t checked < <(sed -n 's/^sg: entity|file|\(.*\): language=[^,]*,appliedRuleCount=[1-9][0-9]*$/\1/p' "$inspect")
rm -f -- "$inspect"
if [ "${#checked[@]}" -gt 0 ] && grep -nIHE '(#|//|/[*])[[:space:]]*ast-grep-ignore' -- "${checked[@]}"; then
  echo "ast-grep-ignore switches a playbook check off. Change the code so the check passes instead." >&2
  status=1
fi
exit "$status"
