# Model runs for roots with state

Some roots meet their users through a sequence of calls, not one: a queue, a cache, a service several clients reach at once, a command that rewrites its own files.
One scenario run cannot reach the order of calls that loses an update or claims a task twice.
Where the tear integration is on the dev shell, drive such a root with a tear model: it draws seeded sequences of the root's actions, several at once when its callers overlap, checks named facts after each step, and shrinks any failure to the fewest steps with a token that replays it.

## Write the model as a driver

- Model the actions the root's callers take and assert what its replies and snapshots must show; never copy its logic into the model.
- Let calls overlap (`concurrency: 2`) wherever callers can overlap in production.
- Plant a bug once to see the model fail, replay the token, and remove the bug.
- Keep the model beside the root and give it its own script, such as `test:tear`, that the pipeline's test step runs when a change touches the root; it stays out of the test command that runs on every change.

## Keep the run, not a frozen test

The run is the evidence: put the command, the runs and seed, and any shrunk failure with its replay token in the change.
Do not add tear property tests to the project's test runner, and do not `tear pin` or `tear export --pins` a failure into a test; the `no-frozen-tear-tests` rule reports both.
A failure in the project is fixed, and its token, replayed once, shows the fix.
A failure in a dependency becomes a dated workaround whose `probe` replays the token and exits 0 while it still fails, so the workaround is flagged once upstream fixes it.
