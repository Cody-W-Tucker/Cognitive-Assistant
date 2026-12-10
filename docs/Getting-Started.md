# Getting Started

## Set up

Enter the development shell with `nix develop`. Load
`workspaces/skills/` in your agent harness, or consume
`lib.artifacts.skills` from the flake. Keep `$CA_HOME` writable; the default
ledger location is under `$XDG_DATA_HOME/cognitive-assistant`.

Start with:

```sh
python -m core doctor
```

The doctor report names missing or stale inputs and suggests the next skill.
Use `persona-interview` to create each profile's
`human_profile.md`, then `persona-compile` to create the shared and
profile-specific artifacts. Use `situation-compass` to investigate a situation
and record its evidence with `python -m core situation add`.

## Commands

The CLI is also available as `ca` from the flake package. See the
[command reference](CLI-and-Command-Reference.md). Situations at grade 2 or
higher can be included in a downstream handoff; replay compiled artifacts after
the eligible ledger or profiles change.

## Verification

Drive the observable workflows with disposable state:

- Fresh checkout: `python -m core doctor` reports missing persona inputs/artifacts
  and suggests `persona-interview` or `persona-compile`.
- Situation record: use `situation template`, add a valid record, then verify
  it with `list` and `handoff`; malformed input must be rejected.
- Stamp freshness: `doctor --stamp` prints the current stamp; after changing a
  profile or eligible ledger item, doctor reports compiled outputs stale.
  Recompile and confirm the stamp is current.

The turn check evaluates the flake at turn end.
