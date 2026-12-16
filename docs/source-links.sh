#!/usr/bin/env bash
set -euo pipefail

[ "${1:-}" = supports ] && exit 0

input=$(cat)
repo=$(jq -r '.[0].config.output.html."git-repository-url" // empty' <<<"$input")
branch=$(jq -r '.[0].config.preprocessor."source-links".branch // "main"' <<<"$input")

dead=0
while IFS= read -r hit; do
  page=${hit%%:*}
  target=${hit#*:](}
  target=${target%%#*}
  case "$target" in
    http://* | https://* | mailto:* | "") continue ;;
  esac
  if [ ! -e "${page%/*}/$target" ]; then
    printf 'source-links: %s links to missing %s\n' "$page" "$target" >&2
    dead=1
  fi
done < <(grep -roE --include='*.md' '\]\([^) ]+' src || true)
[ "$dead" -eq 0 ] || exit 1

if [ -z "$repo" ]; then
  jq '.[1]' <<<"$input"
else
  jq --arg url "$repo/blob/$branch/" '.[1] | walk(
    if type == "object" and (.content | type) == "string" and (.path | type) == "string"
    then ("\\]\\(" + "\\.\\./" * (.path | split("/") | length + 1)) as $root
      | .content |= gsub($root; "](" + $url)
    else . end)' <<<"$input"
fi
