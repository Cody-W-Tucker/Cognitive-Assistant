# PsychoScript workflow spike

Run these commands from the root of a Cognitive-Assistant checkout with
Node 24+ and the project's Python on `PATH`:

```sh
npm ci --prefix spikes/psychoscript-workflow --ignore-scripts
node spikes/psychoscript-workflow/run.mjs "$PWD"
```

The runner copies tracked prompt and skill inputs and creates new `CA_HOME`
and `CA_REPO` directories under the system temporary directory. It prints per-turn
progress and a final JSON summary with their location, the synthetic SOUL path,
and the result file path; the result file holds the full transcript with all gate results.

## Flow

- `driver.js` is the PsychoScript guest. It chooses what to ask, what to run
  concurrently, what to await, and when to return `complete` or `blocked`.
  It does not run `next`, execute shells, read files, or change gate results.
- The fixture host gives the guest named operations, not a shell interface.
  Existing Python CLI handlers own interview and ledger writes, authorship,
  compile inputs and synthesis prompts, alignment rendering and the final
  gates. A small persistent worker pool reuses those handlers without spawning
  a fresh Python process for every call. The existing CLI can still be run on
  the resulting workspace outside the spike.
- The success path is two shared discovery questions, then five new
  validation questions, with a handoff at message 15. Both profiles have
  separate records and receive the shared answers. After discovery, each
  profile must have a current viable verdict. Both are compiled and replayed
  before the held-out questions start.
- The finish requires the full doctor to pass with zero corrupt ledger
  entries, which includes current artifacts and all replay/held-out cases
  matched with the SOUL ahead of the control for both profiles. A miss or a
  lack of viable evidence returns `blocked`. No optimistic `complete`.

## Checks and timing

Run the same command with `--cold` for a Python process per CLI call, or with
`--cold --serial` to serialize those calls. `--self-verify` attempts to grade
a situation using its producer's author, `--fail-case` injects a held-out miss,
and `--budget-block` simulates a readiness review that needs more discovery
than fits the remaining budget.

In three runs per mode, median orchestration time was 446 ms with four warm
Python workers, 3,167 ms with parallel cold calls, and 6,365 ms with serial
cold calls. All three modes ran 108 CLI operations and finished in 15 visible
messages. Deliberate held-out failure, insufficient budget, and attempted
self-verification stopped at messages 7, 5, and 3 respectively.

The fixture uses scripted answers, drafts, predictions and verdicts. It
measures orchestration against real CLI boundaries; it cannot measure persona
quality, the time taken by models and the participant, or whether two
discovery questions suffice for a real person. A harness adapter would need
to dispatch real independent workers with role-specific contexts, persist
turn and job receipts across sessions, and handle the larger range of
readiness and validation results. The fixture judge's exact text comparison
is only a test of the data path.

A supplemental model check used the synthetic SOUL with a fresh predictor,
a separate control, and a judge blind to assignment. The judge rated the
SOUL 5/5 and the control 1/5 on the five synthetic scenarios. The judge
accepted reversibility as enough on the last case, although the reference
also specified that the department run the pilot on its own. This was an
informal check outside the fixture and not validation of a personal SOUL.
