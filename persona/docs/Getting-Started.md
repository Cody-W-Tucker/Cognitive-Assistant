# Getting Started

## Start, resume, or replay

Ask your agent to start your persona interview, resume it, or replay your
persona artifacts. The `persona-interview` skill guides the conversation and
runs the workflow through completion or a blocker.

## Operator setup

Enter the development shell with `nix develop`. Load `persona-interview` from
`.agents/skills/` and shipped skills from `persona/workspaces/skills/`, or consume
shipped skills through `lib.artifacts.skills`. Keep `$CA_HOME` writable; the default
ledger location is under `$XDG_DATA_HOME/cognitive-assistant`.

For direct driver inspection, start with:

```sh
nix run .#ca-workflow -- plan
```

The `persona-interview` skill runs the PsychoScript driver, delegates its
independent worker cards, and presents only the questions and final result.
Run from a writable checkout or set `CA_REPO` to one. Resume with `plan`; the
current question, worker claims, and message budget survive a new harness
session.

The driver allows up to seven question/reply exchanges, holding the fifteenth
message for a handoff or blocker. It batches held-out questions when needed.
Only a current compile and passing independent validation in both profiles
produce a `complete` result. If evidence or validation needs more work than
fits, `blocked` preserves the work already done. A person can elect a fresh
budget with `ca-workflow restart`.

For manual inspection and maintenance, `python -m core card` and `doctor` are
available from the root development shell (or from `persona/`). To run without
the flake package, install the
locked driver dependency with `npm ci --prefix persona/workflow --ignore-scripts` on
Node 24+, then use `node persona/workflow/cli.mjs plan` with Python on `PATH`.
Harness adapters that can keep a process open can use `ca-workflow serve`.
Send one JSON request per line, such as `{"kind":"plan"}`; each response is
`{"ok":true,"event":...}` or `{"ok":false,"error":"..."}`. The process reuses
the same Python worker. Dispatch remains a harness capability.

## Commands

The CLI is also available as `ca` from the flake package. See the
[command reference](CLI-and-Command-Reference.md). Situations at grade 2 or
higher can be included in a downstream handoff; replay compiled artifacts after
the eligible ledger or profiles change.

## Verification

Drive the observable workflows with disposable state:

- Driver: after installing its locked dependency, run
  `python3 -m unittest persona/workflow/test_integration.py -v`. The test supplies
  scripted worker results through the real CLI, from a blank workspace to a
  validated artifact. It also exercises duplicate dispatch, replaying an
  answer receipt, and blocking on corrupt evidence.
- Fresh checkout: `ca-workflow plan` emits the current event; `python -m core
  doctor --stage interview` reports that gate alone.
- Evidence and situation ledgers: use `evidence template/add/list/check` and
  `situation template/add/list/show/handoff`; malformed or unverified local
  quotes are handled as specified in the [CLI reference](CLI-and-Command-Reference.md).
- Discovery loop: drive `plan` through seed tasks and a `compose` event. Propose
  one question covering roots in both profiles; dispatch the predictor tasks,
  ask only on `ask`, and send the verbatim answer via `reply`. Verify the
  shared evidence and comparison work is dispatched, a predictor cannot check
  its own prediction, and a grade 2 compass plus a match settles a situation.
  A viability verdict goes stale when its inputs change.
- Lean main context: `card ID` prints the worker prompt and claims it; resume
  with `plan` without dispatching a second copy of running work. Retry a known
  stopped worker through `retry`. Two misses on the same hypothetical send it
  to a compiler; three consecutive misses across rewrites defer the root.
  After five checked turns with a settled example, expect independent readiness
  review rather than another question. Two blocked reviews pause for input.
- Compile ensemble: with a current `viable` verdict, `compile prepare --profile P` writes a draft prompt;
  provide at least three finished candidates and run `compile synthesize`. A candidate
  without the completion marker gets the finish card and is left out of
  synthesis; touching an older run directory does not change the run that
  the workflow and `doctor` resume, and `doctor --stage compile` shows its progress.
- Blind test: replay both profiles before asking for held-out cases. Drive
  two settled roots citing a single answer through `blind start` and check
  for one case with the original question. Confirm neither predictor sees
  the answer or follow-up, and the judge gets just the paired answer. Drive
  misses through diagnosis to recompilation, one targeted interview entry,
  or human review. For recompile, have a fresh independent blind worker
  submit one atomic adjustment batch covering each miss once; verify active
  rules survive draft and synthesis without raw test text and invalidate the
  compile when changed. Before `blind start`, independently review exact target
  excerpts against the current adjustment fingerprint and artifact digest;
  a problem pauses for human review. Check that `blind start` snapshots the
  tested artifacts, that the repair `compile prepare` copies them to
  `baseline/` and adds the tested profile to the draft and synthesis prompts,
  that posture, SOUL and skill cards revise the baseline copies, and that a
  replay case matched in the previous judged run shows as regressed in
  `blind show` and the diagnosis card. Check replay regression and fresh
  held-out transfer with the bank disabled for adjusted profiles. Try a tie
  and verify the extra case, then the retry limit.
  `doctor --stage validate` passes only when every case matched and the
  outputs beat the control.
- Alignment spec: create cues with `alignment-spec skeleton`, then validate and
  render with `alignment-spec build --cues FILE`.
- Skills: `skill list` and `skill review SLUG` report inventory and linked
  evidence/situations.
- Doctor stamp: `doctor --stamp` reports the compile stamp and health of the
  process gates.

The turn check evaluates the flake at turn end.
