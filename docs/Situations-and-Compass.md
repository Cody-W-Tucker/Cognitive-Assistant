# Situations and Compass

The situation ledger is append-only evidence for persona-level translation. A correction matters only as part of a situation. Runtime records live at `$CA_HOME/ledger/situations.jsonl` (default CA home is selected by `core.paths.ca_home`). A revision appends a record with `supersedes`; it never edits the prior row. A corrupt or invalid line is ignored: it never hides the valid records around it, and `doctor` reports how many such lines to repair or remove by hand.

## Record

Each JSONL row has an assigned `id` and `created_at`, nullable `profile` (`existential` or `operational`), one-line `summary`, `translation` (what the person said and meant), `compass`, computed `grade`, `reason`, free-form `model`, and optional `supersedes`. Compass has exactly `north`, `west`, `east`, and `south`; each contains string `findings` and `evidence`, an array of `{source, quote}` strings. Sources are free-form locators such as a file, session ID, or URL.

## Grade

The CLI computes grade from evidence counts, never from an input grade. Grade 0 means no quotes; grade 1 means evidence exists but South is absent, fewer than three directions have evidence, or there are fewer than three quotes. Grade 2 requires South, at least three evidenced directions, and three quotes total. Grade 3 requires all four directions, at least two South quotes, and six quotes total. Missing South caps the grade at 1 because actual follow-through is decisive. Handoff defaults to grade 2; lower-grade records remain in the ledger but are excluded.

## Commands

Commands are available as `ca situation ...` with the flake package or `python -m core situation ...` from a checkout:

- `template` prints an empty record skeleton.
- `add [FILE|-]` validates and appends JSON (stdin by default), then reports ID, grade, and directions without evidence.
- `list [--min-grade G] [--profile P] [--json]` lists current, non-superseded records; `show ID` prints one.
- `handoff [--min-grade G] [--limit N] [--profile P] [--output FILE]` emits a prompt with eligible records, evidence, and the count excluded below the bar. West recurrence breaks ties after grade; recency follows.

The handoff is for an external harness/agent. It asks that consumer to search for further positive and negative examples and propose positive persona (SOUL/human_profile) decoding-rubric edits citing ledger IDs. This repository performs deterministic bookkeeping only; it does not gather evidence or call models.

Use `doctor` to inspect ledger coverage and compiled artifact freshness.
`persona-compile` reads only situations meeting the grade-2 handoff bar and
replays resulting profile artifacts; `situation handoff` is for the downstream
learning loop. See [Getting Started](Getting-Started.md).
