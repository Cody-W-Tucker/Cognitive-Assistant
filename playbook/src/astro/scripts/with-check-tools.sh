#!/usr/bin/env sh
set -eu

if [ "$#" -eq 0 ]; then
  printf '%s\n' 'Usage: sh scripts/with-check-tools.sh setup | COMMAND [ARG ...]' >&2
  exit 2
fi

setup=false
if [ "$1" = setup ]; then
  setup=true
  set -- env HUSKY=0 npm ci --include=dev
fi

started=$(mktemp)
trap 'rm -f "$started"' EXIT

status=0
nix develop .#check --command sh -c '
  started=$1
  shift
  printf "%s\n" started > "$started" || exit
  exec "$@"
' sh "$started" "$@" || status=$?

if [ ! -s "$started" ]; then
  printf '%s\n' 'Setup failed: could not start the Nix check shell.' >&2
  exit 2
fi

if [ "$setup" = true ] && [ "$status" -ne 0 ]; then
  printf '%s\n' 'Setup failed: npm ci could not install the locked dependencies.' >&2
fi
exit "$status"
