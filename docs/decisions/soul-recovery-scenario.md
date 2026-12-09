# Recover a living SOUL generation

Run from the repository root inside `nix develop`. Use a disposable CA home
and Hermes directory to see what activation and rollback do without touching
real assistant state.

```bash
sample=$(mktemp -d /tmp/ca-soul.XXXXXX)
export CA_HOME="$sample/state"
mkdir "$sample/hermes"
printf 'Scenario wrapper marker\n' > "$sample/prefix.md"
python -m core soul compile
python -m core soul compile
python -m core soul compile --prefix-file "$sample/prefix.md"
python -m core soul link "$sample/hermes"
head -n 6 "$sample/hermes/SOUL.md"
python -m core soul rollback 1
head -n 6 "$sample/hermes/SOUL.md"
python -m core journal-compact
python -m core soul status
```

The second compile should reuse generation 1. Adding the wrapper should
activate generation 2, and the file Hermes reads should then include the
marker. After rollback it should read generation 1 without re-linking, and
the marker should be gone. The compacted journal should report two
`soul_compiled` events and one `soul_rolled_back` event.
