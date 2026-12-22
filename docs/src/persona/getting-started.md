# Getting Started

## Start, resume, or replay

Ask your agent to start your persona interview, resume it, or replay your
persona artifacts. The `persona-interview` skill runs each situation through
the shared interview loop and drives the persona build through completion
or a blocker.

## Operator setup

Enter the development shell with `nix develop`. Load `persona-interview` from
`.agents/skills/`. Run the workflow from a public prompts repository, which
receives the finished SOUL and skills; see [Workspaces](workspaces.md). Keep `$CA_HOME` writable; the default
ledger location is under `$XDG_DATA_HOME/cognitive-assistant`.

The `persona-interview` skill uses the shared `interview` loop: the model
directs the steps through the interview plugin or CLI (`interview schema`,
`interview call NAME`), and persona operations arrive as consumer tools.
Run from the prompts repository or set `CA_REPO` to it. An open case and
its worker claims survive a new harness session; resume the case instead of
opening a new one.

Each situation is one case. The case records evidence per compass
direction with `compass_set`. North is the origin context and goal. West
is the same pattern in separate cases. East is a real counterexample or
limit. South is how the person acts. A direction marked `found` needs at
least one source. Once a lesson is drafted, a case holds when South is
found and East is found or covered by a matched blind prediction. The
verdict reports each direction's status and a grade counting sourced
found directions. When history already shows the limit, record East as
found and ask no hypothetical. Otherwise a hypothetical tests only
where the lesson stops applying, never a variation of the topic. A validated
finish requires a current compile and passing independent validation in both
profiles; a build-scope person override can finish instead (see
[Workspaces](workspaces.md#publishing)).

For direct legacy driver inspection, start with:

```sh
nix run .#ca-workflow -- plan
```

The legacy driver remains available and unchanged, with its own message
budget: up to seven question/reply exchanges, holding the fifteenth message
for a handoff or blocker. It batches held-out questions when needed. If
evidence or validation needs more work than fits, `blocked` preserves the
work already done. A person can elect a fresh budget with
`ca-workflow restart`. Resume the legacy path with `plan`.

For manual inspection and maintenance, `python -m core card` and `doctor` are
available from the root development shell (or from `persona/`). To run without
the flake package, install the
locked driver dependency with `npm ci --prefix persona/driver --ignore-scripts` on
Node 24+, then use `node persona/driver/cli.mjs plan` with Python on `PATH`.
Harness adapters that can keep a process open can use `ca-workflow serve`.
Send one JSON request per line, such as `{"kind":"plan"}`; each response is
`{"ok":true,"event":...}` or `{"ok":false,"error":"..."}`. The process reuses
the same Python worker. Dispatch remains a harness capability.

## Commands

The CLI is also available as `ca` from the flake package. See the
[command reference](cli-reference.md). Situations at grade 2 or
higher can be included in a downstream handoff; replay compiled artifacts after
the eligible ledger or profiles change.

## Verification

Drive the observable workflows with disposable state:

- Shared interview loop: drive one case end to end — open it, save the
  person's account, draft the lesson, fill the compass with
  `compass_set` (South found with a source; East found, or left for a
  matched prediction), add one opposite-edge hypothetical unless East is
  already found, have a fresh worker predict blind, ask, and have a
  different fresh worker compare. Expect the case to hold once South is
  found and East is covered, with the verdict reporting the compass and
  grade, and confirm a held
  persona lesson lands as quote-checked evidence and one pending situation
  through `persona_record_lesson`. Drive an alignment case to its Langfuse
  corrected output and confirm the lesson and holds verdict come from the
  case, not the caller. Automated test suites and fixtures were deliberately
  removed; drive the workflows instead of re-adding them.
- Fresh checkout: `interview schema` lists the loop and selected consumer
  operations; `ca-workflow plan` emits the current legacy event;
  `python -m core doctor --stage interview` reports that gate alone.
- Evidence and situation ledgers: use `evidence template/add/list/check` and
  `situation template/add/list/show/handoff`; malformed or unverified local
  quotes are handled as specified in the [CLI reference](cli-reference.md).
- Legacy discovery loop: drive `plan` through seed tasks and a `compose` event. Propose
  one question covering roots in both profiles; dispatch the predictor tasks,
  ask only on `ask`, and send the verbatim answer via `reply`. Verify the
  shared evidence and comparison work is dispatched, a predictor cannot check
  its own prediction, and a grade 2 compass plus a match settles a situation.
  A viability verdict goes stale when its inputs change.
- Legacy lean main context: `card ID` prints the worker prompt and claims it; resume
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
