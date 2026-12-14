status=0
printed=0
read -ra steps <<<"$TURN_CHECK_STEPS"
for step in "$PLAYBOOK_TURN_CHECK" "${steps[@]}"; do
  step_status=0
  report=$("$step" "$@") || step_status=$?
  if [[ $report == *[![:space:]]* ]]; then
    [ "$printed" -eq 0 ] || echo
    printf '%s\n' "$report"
    printed=1
  fi
  [ "$step_status" -eq 0 ] || status=1
done
exit "$status"
