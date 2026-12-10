# Getting Started

## Set up

Enter the development shell with `nix develop`. Load loop skills from
`.agents/skills/` and shipped skills from `workspaces/skills/`, or consume
shipped skills through `lib.artifacts.skills`. Keep `$CA_HOME` writable; the default
ledger location is under `$XDG_DATA_HOME/cognitive-assistant`.

Start with:

```sh
python -m core doctor
```

`persona-workflow` orchestrates stages and delegates bounded work to subagents.
The doctor reports stage health and gates progression. Use the evidence and
situation commands to record atomic evidence and compass clusters; compile
preparation/synthesis and alignment-spec commands support artifact work.

## Commands

The CLI is also available as `ca` from the flake package. See the
[command reference](CLI-and-Command-Reference.md). Situations at grade 2 or
higher can be included in a downstream handoff; replay compiled artifacts after
the eligible ledger or profiles change.

## Verification

Drive the observable workflows with disposable state:

- Fresh checkout: `python -m core doctor` reports the current stage and pending
  gates; `doctor --stage interview` reports that gate alone.
- Evidence and situation ledgers: use `evidence template/add/list/check` and
  `situation template/add/list/show/handoff`; malformed or unverified local
  quotes are handled as specified in the [CLI reference](CLI-and-Command-Reference.md).
- Compile ensemble: `compile prepare --profile P` writes a draft prompt;
  provide at least three candidates and run `compile synthesize`.
- Alignment spec: create cues with `alignment-spec skeleton`, then validate and
  render with `alignment-spec build --cues FILE`.
- Skills: `skill list`, `skill review SLUG`, and `skill diff SLUG FILE` report
  inventory, linked evidence/situations, and proposed changes.
- Doctor stamp: `doctor --stamp` reports the compile stamp and health of the
  process gates.

The turn check evaluates the flake at turn end.
