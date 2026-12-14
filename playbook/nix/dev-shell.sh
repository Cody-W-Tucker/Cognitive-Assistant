command=${0##*/}
case "$command" in
  format) git ls-files -z '*.nix' | xargs -0r nixfmt --; exit ;;
  check-formatting) git ls-files -z '*.nix' | xargs -0r nixfmt --check --; exit ;;
esac

playbook="path:$PWD"
for dir in src/*/; do
  [ -f "$dir/flake.nix" ] || continue
  (
    cd "$dir"
    inputs=(--no-write-lock-file)
    if grep -q playbook flake.nix; then
      inputs+=(--override-input playbook "$playbook")
    fi
    if [ "$command" = build ]; then
      echo "building $dir"
      nix build --no-link "${inputs[@]}" ".#devShells.$TEMPLATE_SYSTEM.default"
    else
      echo "checking $dir"
      nix flake check --all-systems --no-build "${inputs[@]}"
    fi
  )
done
