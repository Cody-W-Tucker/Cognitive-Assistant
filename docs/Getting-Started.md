# Getting Started

## Set up

Enter the development shell with `nix develop`. Load loop skills from
`.agents/skills/` and shipped skills from `workspaces/skills/`, or consume
shipped skills through `lib.artifacts.skills`. Keep `$CA_HOME` writable; the default
ledger location is under `$XDG_DATA_HOME/cognitive-assistant`.

Start with:

```sh
python -m core next
```

`persona-workflow` runs the cards from `python -m core next` and delegates
bounded work with the card prompt. The doctor reports stage health and gates
progression.

## Commands

The CLI is also available as `ca` from the flake package. See the
[command reference](CLI-and-Command-Reference.md). Situations at grade 2 or
higher can be included in a downstream handoff; replay compiled artifacts after
the eligible ledger or profiles change.

## Verification

Drive the observable workflows with disposable state:

- Fresh checkout: `python -m core next` reports the current card; `doctor
  --stage interview` reports that gate alone.
- Evidence and situation ledgers: use `evidence template/add/list/check` and
  `situation template/add/list/show/handoff`; malformed or unverified local
  quotes are handled as specified in the [CLI reference](CLI-and-Command-Reference.md).
- Discovery loop: with a pending notes entry, `next` returns the evidence card
  and `next --stage interview` the question card; a draft gets a
  compass-compile card, a same-author or earlier-author verifier is rejected,
  a grade below 2 needs open questions or a set-aside, and with everything
  settled `next` asks for a viability verdict that goes stale when evidence
  changes.
- Compile ensemble: with a current `viable` verdict, `compile prepare --profile P` writes a draft prompt;
  provide at least three candidates and run `compile synthesize`.
- Alignment spec: create cues with `alignment-spec skeleton`, then validate and
  render with `alignment-spec build --cues FILE`.
- Skills: `skill list`, `skill review SLUG`, and `skill diff SLUG FILE` report
  inventory, linked evidence/situations, and proposed changes.
- Doctor stamp: `doctor --stamp` reports the compile stamp and health of the
  process gates.

The turn check evaluates the flake at turn end.
