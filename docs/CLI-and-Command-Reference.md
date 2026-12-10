# CLI Reference

Run `python -m core <command> --help` for command help. The flake package
provides the same interface as `ca`.

## Doctor

`python -m core doctor [--profile existential|operational] [--json] [--stamp]`

Checks checkout and CA home, profile content and tool specs, compiled artifact
freshness, stored skills, and ledger summary. It suggests the next skill or
command for missing/stale items. `--json` emits structured findings;
`--stamp` prints the current compile stamp. Doctor exits 1 when any finding
is MISSING or STALE, and 0 otherwise.

## Situations

- `situation template`: print a record skeleton.
- `situation add [FILE|-]`: validate JSON and append it; stdin is the default.
- `situation list [--min-grade G] [--profile P] [--json]`
- `situation show ID`
- `situation handoff [--min-grade G] [--limit N] [--profile P] [--output FILE]`

Grades are computed from evidence. Handoff defaults to grade 2. The ledger is
stored at `$CA_HOME/ledger/situations.jsonl`.

## Profiles

`python -m core list-profiles` prints registered profile names.
