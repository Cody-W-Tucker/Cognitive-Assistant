---
name: playbook-evaluate
description: Find the tacit lessons in this project's recent agent work, trace each to the cause underneath, and write it as prose into the project's agent instruction files and skills, with a record of where it came from. Runs every few weeks, never in the session that did the work.
disable-model-invocation: true
internal: true
---

# Evaluate

Find the causes behind this project's repeated corrections and write them where the next session will read them.
A person accepts each edit before it lands.
For how that looks in practice, read `references/example-no-comments.md` before you start.

## Before you start

If this session did any of the work under review, tell the person to start a new session and run this skill again there, and stop.

The project's lessons live in its `lessons` directory, one JSON record each.
Run `nix run --inputs-from . playbook#playbook-lessons -- window --dir lessons`: the window is everything since that date, or all the history there is when it says `never`.

## Find the sources

Look for each of these yourself, and keep to this project.

- **Langfuse:** use the `langfuse` CLI (`langfuse api traces list`, `langfuse api observations list`, `langfuse api scores list`, `langfuse api help`), a Langfuse MCP server, or the `langfuse` skill to query this project's traces, observations, and scores in the window. Check `LANGFUSE_BASE_URL` (or `LANGFUSE_HOST`) and its keys in the environment.
- **Tools in this session:** list the MCP servers and tools you have, and use any that search memory or traces for this project.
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
- Low or failing Langfuse scores in the window, and the traces or observations they point to.

Keep a pointer to the Langfuse trace ID for each signal while you work; pointers stay in this session and never go into a lesson.

Evaluate is for tacit lessons: what people correct without saying why.
A one-off incident, such as a leaked secret, is not one; it calls for a deterministic guard, and goes to the playbook through the playbook product's `playbook-report-issue` skill.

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
A lesson whose check exists but did not reach the agent is a gap for the wiring or fitting step of the playbook product's `playbook-bootstrap` skill, not a new lesson.

## Write the lessons

Each lesson goes where the agent will meet it: the agent instruction file nearest the work it governs, or a skill when it applies only in one situation.
When an integration this project has set up `holds` that kind of judgment, as `nix run --inputs-from . playbook#playbook-integrations -- json` shows, the lesson goes there through the integration's skill instead.
Carry `when`, `notice` and `do`, in the fewest words that hold them; the origin stays in the record.

Present each proposed edit beside the Langfuse trace IDs, scores, and commits that support it so the person accepts or rejects each edit with its evidence beside it.
Make the accepted edits and open the change for review by someone other than this session.

For each lesson the person accepts, write `lessons/<id>.json` with these fields:

- `status`: `prose`; `form`: `agent-instruction` or `skill`; `prose`: the files the lesson was written into.
- `when`, `notice`, `do`: the lesson.
- `origin`: what kept going wrong, how often and what it cost, told without private details, names, clients or code.
- `retire_when`: what the work would have to show for the lesson to stop mattering.
- `signals`: how many signals it rests on; `reviewed`: today's date.

Run `nix run --inputs-from . playbook#playbook-lessons -- check --dir lessons`.

## Judge the rules on trial

A rule on trial ships with `severity: hint` and a lesson whose status is `new`.
Count traces for it only from when it was on trial: the commit in git history that shipped it at `severity: hint` as its lesson became `new`.
Committed code under-counts what agents write, because a corrected mistake leaves no trace there; count the warnings agents were shown instead.
After an edit, OpenCode and Antigravity append `This file breaks the project's rules.` to its result, then one `<file>:<line>: <severity> [<rule id>] <message>` line per finding.
Search this project's Langfuse traces in the window for that sentence, in the edit's output or in the input of the generation after it, to count the warnings.
Count a harness's eligible edits only from the first time that sentence appears in that harness's traces, for any rule and in any project; this is the one search that looks beyond this project, because a project with clean code may never show a warning of its own.
Count exposure separately, from the harness and tool recorded in the traces: an eligible edit is OpenCode's `edit`, `write` or `patch`, or Antigravity's `edit_file` or `write_file`, on a file in the rule's language, counted whether or not its result carried the sentence, so a clean edit counts too.
Writes by shell commands or any other tool are not eligible, even in a session that receives these warnings, and neither are edits in other harnesses, which show no such warning.
Count for each rule:

- `edits`: eligible edits.
- `warned`: distinct pairs of session and file where the rule appeared. A warning repeated by later edits to the same file counts once.
- `fixed`: those pairs where a later eligible edit in the same session no longer brought the warning back and the code shows the cause gone.
- `wrong`: those pairs where the code was right and the rule was not, from reading them.

Leave out a finding the file already had before the session.
Claude Code and Pi show rules through a language server and other harnesses may show none, so a missing warning there says nothing.
Before that first appearance, or when it never appears, warnings may not have been reaching agents: the count is unknown, not zero, and the rule stays on trial.
When the traces hold no eligible edits, or their harness and tool cannot be read, the count is unknown, not zero: leave the rule on trial and report the gap.

- `warned` in at least 5 distinct files across at least 3 sessions, at least 80% of those pairs `fixed`, and at most 1 in 10 `wrong`: set the rule to `severity: error`, and the lesson to `status: extracted` and `form: check` with the rule in `mechanism`.
- At least 3 `wrong` pairs, at least 1 in 5 of the `warned` pairs: narrow the rule, or delete it with its test and set the lesson to `retired`.
- Never `warned` in two full evaluation windows, each at least 14 days long and each with at least 50 eligible edits: delete the rule and its test, and set the lesson to `retired` with both windows' numbers in the change.
  A window is full only when the rule was put on trial on or before its starting `reviewed` date: the previous `reviewed` date for the earlier window, and the `reviewed` date carried into this evaluation for the current one.
  A window that starts before a harness's first appearance of the sentence is not a full window for that harness, the same as one cut short by the trial date.
  Put on trial partway through a window, that window is cut short and never counts, however long the part from the trial date to its end is and however many eligible edits it holds.
  The two windows are the current one and the one before it: split the traces at the `reviewed` date this lesson carried into this evaluation, and search the earlier part back to the previous `reviewed` date in the lesson's git history, counting eligible edits and warnings in each part.
  When there is no earlier `reviewed` date, there is no prior window. The search in the window above counts only the current part.
- Anything else stays on trial, with the counts reported; set `reviewed` to today.

## Review the lessons already recorded

For each lesson in `playbook-lessons list --dir lessons`, look at the work in the window and set `reviewed` to today.

- `prose` whose signals stopped: set `proven`.
  Read how agents acted on it: when they always do the same mechanical thing, such as running one command or swapping one tool for another, say so in the record; Extract can move that into a check, and no agent needs to read the prose again.
- `prose` whose signals did not stop: rewrite the lesson and its prose from the new evidence.
- Any lesson whose problem the work no longer shows, for reasons other than the lesson: set `retired`, with the evidence in the change.

A lesson stays until the work shows it no longer matters, even when its payoff is too slow to measure.

## Report on integrations on trial

For each integration on the project's dev shell whose status in `nix run --inputs-from . playbook#playbook-integrations -- list` is `trial`, run its program with its record's `usage` arguments, and read the window's work against its `settle_when` and `retire_when`.
Report what that shows to the person; settling or retiring it is a feature request through the playbook product's `playbook-request-feature` skill, sent only once they agree.
