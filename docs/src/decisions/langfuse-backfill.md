# Backfilling Langfuse from session stores

Decided 2026-12-22.

## Decision

Session history that live tracing never captured is backfilled into Langfuse
once, with [asq (agent-session-query)](https://github.com/itswl/agent-session-query)
v1.6.23. Its `asq otel` command reads each harness's local store and sends one
trace per turn, marking every span with `asq.source`, `asq.session` and
`asq.turn`. It runs per machine as a one-off; it is not installed or scheduled.

A backfill follows these rules:

- **Skip what is already traced.** Leave out any session, and any subagent
  session whose parent chain leads to one, that already has a trace in
  Langfuse. Live tracing was patchy on some machines, so a date cutoff alone
  is not enough.
- **Claude Code: only `entrypoint == "cli"` transcripts.** The Claude Agent
  SDK writes ordinary Claude Code transcripts under `~/.claude/projects/`
  when OpenCode or another app drives Claude. Those turns already arrive
  through that harness's own trace (`entrypoint` `opencode`, `sdk-ts`,
  `sdk-cli`), so sending them again duplicates them under different IDs.
- **Filter copies, never the stores.** asq has no session or `entrypoint`
  filter, so point it at filtered copies with `--path`: a directory of links
  for Claude Code and Pi, and a copy of `opencode.db` with the skipped
  sessions removed from both `session` and `session_v2` (asq reads
  `session_v2`). Hermes cannot be relocated with `--path`; set `HERMES_HOME`
  and filter its output by `(source, session, turn)` instead.
- **Dry-run first.** Run `asq otel --dry-run --json --agents --content asks
  --since all --source <name>` and check the session and turn counts, and
  that no session is already in Langfuse, before sending. Without
  `--since all`, asq selects only recent turns.
- **Name the traces before sending.** asq names each trace after the prompt.
  Rename them once, in the dry-run output, to the harness's trace name
  (`opencode.turn`, `Hermes turn`, `Claude Code turn`, `Pi Turn`, and
  `Codex turn` / `Grok turn` where no live name exists): set the
  parentless span's name and replace `langfuse.trace.name` where asq set
  it. Then send the edited payloads to the collector endpoint. The rename is
  a one-time edit of the data, not a collector rule.
- **Send through the collector.** Use
  `https://langfuse.homehub.tv/api/public/otel`, which nginx routes to the
  nas OpenTelemetry collector, so tool spans get the same names as live
  traces.

asq's sent ledger (`~/.local/state/asq/otel-ledger.db`) is per machine and
only prevents resending its own turns; it does not know about live traces or
other machines. The rules above are what prevent duplicates.

## Why

The first nas backfill sent every Claude Code transcript and so duplicated
1,409 turns that OpenCode and Pi had already traced; they were deleted by
trace ID. The Beast backfill then went out with prompt text as trace names
and was deleted and resent with harness names. Langfuse in v4 `events_only`
mode cannot edit a stored trace, so every correction after sending costs a
delete and a resend.

The person preferred a one-time rename of the data to a standing collector
rule:

> "If there was a stateful way to do that, I'd prefer it. As opposed to
> having that be a rule going forward"

## What was sent

| Machine | Source | Turns |
|---|---|---|
| nas | OpenCode before 2026-09-15, Hermes before 2026-10-14, Claude Code | 1,783 / 2,248 / 239 traces kept |
| Beast | OpenCode, Pi, Claude Code `cli`, Codex, Grok | 2,293 / 1,531 / 144 / 4 / 3 |

The nas traces were sent before the collector stripped asq's `execute_tool`
tool-name prefix, so their tool spans keep raw names such as `bash` and
`read_file`.
