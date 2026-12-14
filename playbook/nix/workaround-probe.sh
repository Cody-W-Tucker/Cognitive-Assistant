set -uo pipefail
name=$1
fixed=$2
reproduce=$3
"$reproduce"
status=$?
case $status in
  0) exit 0 ;;
  1) printf '%s\n' "$fixed" >&2 ;;
  *)
    printf 'The probe for workaround `%s` failed with status %s before it could tell whether the breakage still happens. Fix the probe: exit 0 means it still breaks, 1 means it no longer does.\n' "$name" "$status" >&2
    ;;
esac
exit 1
