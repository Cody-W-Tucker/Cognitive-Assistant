---
name: playbook-evaluate
description: Find the tacit lessons in this project's recent agent work, trace each to the cause underneath, and write it as prose into the project's agent instruction files and skills, with a record of where it came from. Runs every few weeks, never in the session that did the work.
disable-model-invocation: true
---

# Evaluate

Evaluate looks past the corrections a person makes to the cause they could not put into words, and writes it where the next session will read it.
It works on the project it is run from: it finds its own sources and decides what the work shows, and a person accepts each edit before it lands.
For how that looks in practice, read `references/example-no-comments.md` before you start.

## Before you start

If this session did any of the work under review, tell the person to start a new session and run this skill again there, and stop.
An agent reviewing what it just did only restates it.

The project's lessons live in its `lessons` directory, one JSON record each.
Run `nix run --inputs-from . playbook#playbook-lessons -- window --dir lessons`: the window is everything since that date, or all the history there is when it says `never`.

## Find the sources

Do not wait to be told where the work is recorded; look, and keep to this project.

- **Backpass:** if `backpass` is on the path, it is the engine for this whole skill: it reads this project's sessions from every harness, finds what helped, what was ignored and what was missing, and proposes edits to the agent instruction files and skills.
  Point it at every agent instruction file and skills directory in the project, nested ones included, and run it over the window; `backpass --help` shows how this version takes them.
- **Tools in this session:** list the MCP servers and tools you have, and use any that search past sessions, memory or traces for this project.
- **Tracing:** look for a tracing service in the environment, such as `LANGFUSE_HOST` with its keys, or an OpenTelemetry endpoint, and query this project's traces in the window.
- **Harness history:** where Backpass is missing, read the session stores directly, such as `~/.claude/projects`, OpenCode's storage directory and `~/.codex/sessions`, keeping to sessions in this project's directory.
- **Git:** read this project's commits, review comments and reverted changes in the window.

Report which sources you found and which you looked for and did not, so a missing source becomes a gap someone can fill.

## Gather the signals

Read the work itself, not summaries of it.
Look for:

- The same correction given to an agent twice or more, in any words.
- A reasoning trace that says "I have to remember to", "the user prefers", "don't forget", or argues itself out of a standing instruction.
- An instruction in an agent instruction file, skill or prompt that keeps being broken.
- A check that agents keep working around instead of fixing the cause.
- A diff a person rewrote by hand after the agent finished.
- A comment or instruction added to stop a mistake from happening again.

Keep a pointer to the trace for each signal while you work; pointers stay in this session and never go into a lesson.

Evaluate is for tacit lessons: what people correct without saying why.
A one-off incident, such as a leaked secret, is not one; it calls for a deterministic guard, and goes to the playbook through `playbook-report-issue`.

## Find the cause

A signal is a symptom: what the person saw.
The lesson is the cause: the situation the agent misread and the move it should have made.

For each group of signals:

1. Ask what the agent believed at the moment it went wrong, from its reasoning, not from the outcome.
2. Ask why that belief was reasonable from where it stood; the answer is usually a default that does not hold here.
3. Keep asking until the cause, fixed, would have prevented every signal in the group and others you have not looked at yet.
4. Test it: predict one more place the cause should show up, and look. If it is not there, the cause is wrong or too broad.

Write each lesson as compressed situational salience, in three parts:

- **When:** the situation, recognizable from inside the work, without tool names.
- **Notice:** the one fact in that situation that changes what is right.
- **Do:** the move that fact calls for.

A lesson that cannot be written this way is still a symptom; keep digging or drop it.
Drop a group when it has one occurrence, when an existing lesson already carries it, or when it is a preference rather than a lesson.
A lesson whose check exists but did not reach the agent is a gap for the wiring or fitting step of `playbook-bootstrap`, not a new lesson.

## Write the lessons

Each lesson goes where the agent will meet it: the agent instruction file nearest the work it governs, or a skill when it applies only in one situation.
When an integration this project has set up `holds` that kind of judgment, as `nix run --inputs-from . playbook#playbook-integrations -- json` shows, the lesson goes there through the integration's skill instead.
Carry `when`, `notice` and `do`, in the fewest words that hold them; the origin stays in the record.

With Backpass, shape its proposals by the causes you found, then review them through `backpass apply`, so the person accepts or rejects each edit with its evidence beside it.
Without it, make the edits yourself and open the change for review by someone other than this session.

For each lesson the person accepts, write `lessons/<id>.json`, shaped like the playbook's `lessons/no-comments.json`:

- `status`: `prose`; `form`: `agent-instruction` or `skill`; `prose`: the files the lesson was written into.
- `when`, `notice`, `do`: the lesson.
- `origin`: what kept going wrong, how often and what it cost, told without private details, names, clients or code.
- `retire_when`: what the work would have to show for the lesson to stop mattering.
- `signals`: how many signals it rests on; `reviewed`: today's date.

Run `nix run --inputs-from . playbook#playbook-lessons -- check --dir lessons`.

## Replay the rules on trial

A rule on trial ships with `severity: hint` and a lesson whose status is `new`.
Committed code under-counts what agents write, because a corrected mistake leaves no trace there.
Run `nix run --inputs-from . playbook#playbook-replay -- --since <window date>`, without `--since` when the window is `never`.
`writes` is what agents wrote in the rule's language, `matched` and `sessions` how often that code brought in the pattern, and `corrected` how often a later edit in the same session took it out.

- Agents write it and it gets corrected: set the rule to `severity: error`, and the lesson to `status: extracted` and `form: check` with the rule in `mechanism`.
- Agents do not write it over two evaluation windows, with writes in its language in both: delete the rule and its test, and set the lesson to `retired` with the numbers in the change.
- Anything else stays on trial; set `reviewed` to today.

## Review the lessons already recorded

For each lesson in `playbook-lessons list --dir lessons`, look at the work in the window and set `reviewed` to today.

- `prose` whose signals stopped: set `proven`.
  Read how agents acted on it: when they always do the same mechanical thing, such as running one command or swapping one tool for another, say so in the record; Extract can move that into a check, and no agent needs to read the prose again.
- `prose` whose signals did not stop: rewrite the lesson and its prose from the new evidence.
- Any lesson whose problem the work no longer shows, for reasons other than the lesson: set `retired`, with the evidence in the change.

A lesson stays until the work shows it no longer matters, even when its payoff is too slow to measure.

## Report on integrations on trial

For each integration on the project's dev shell whose status in `nix run --inputs-from . playbook#playbook-integrations -- list` is `trial`, run its program with its record's `usage` arguments, and read the window's work against its `settle_when` and `retire_when`.
Report what that shows to the person; settling or retiring it is a feature request through `playbook-request-feature`, sent only once they agree.
