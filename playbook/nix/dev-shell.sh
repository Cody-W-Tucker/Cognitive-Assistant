command=${0##*/}
root=$(git rev-parse --show-toplevel)
cd "$root/playbook"
case "$command" in
  format) git ls-files -z '*.nix' | xargs -0r nixfmt --; exit ;;
  check-formatting) git ls-files -z '*.nix' | xargs -0r nixfmt --check --; exit ;;
esac

playbook="git+file://$root?shallow=1"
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
