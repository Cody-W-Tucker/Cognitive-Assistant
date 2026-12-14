---
name: playbook-extract
description: Turn the rules this project's agent instruction files and skills state in prose into deterministic checks, so the agent no longer has to read and follow them, then offer what would help other projects back to the playbook. Never in the session that wrote the prose.
disable-model-invocation: true
---

# Extract

Evaluate writes lessons as prose; Extract takes the prose an agent has to read and follow and turns what can be decided mechanically into a check.
When a project's instructions say "use pnpm, not npm", the agent should never need to read that: a check finds every `npm` and rewrites it to `pnpm`.
Once the check carries a rule, its prose goes.

## Before you start

If this session wrote the prose you are about to extract, tell the person to start a new session and run this skill again there, and stop.

Read every agent instruction file and skill in the project, nested ones included, and run `nix run --inputs-from . playbook#playbook-lessons -- list --dir lessons`.
Read the rules the project runs, so what you add fits beside them and does not repeat one: its own and the copies it took in `checks/rules`, and the playbook baseline `checks/playbook.yml` names, which `playbook-rules status` lists.
When prose is a narrower or wider case of a rule the project owns, change that rule instead of adding a second; for a baseline rule, `playbook-rules take <id>` copies it into `checks/rules` to change.

## Where each piece belongs

A check steers the next agent; it does not record history.
Sort every piece of prose before building anything:

| What it is | Where it goes |
| --- | --- |
| How the project thinks, and calls that need judgment | Prose in the nearest agent instruction file, or in a set-up integration whose record `holds` that kind of judgment, written through its skill |
| A habit a capable model brings from its training that is wrong here, in code that still builds | A rule in `checks/rules` |
| Anything that breaks the build or evaluation, or adds a warning | Nothing new: the end-of-turn check, `nix flake check` and the pipeline's lint already report the whole class |
| A fact about one file or service | Where the project records decisions, not a check |
| Behavior only a running system shows | A verification step; see `playbook-verify` |
| A past bug | Git history, unless a training habit caused it |

An instruction that says "run X after changing Y" goes where X runs by itself: in the language server while editing, in the pipeline's lint or a gate, or, when X shows whether the code still evaluates or compiles, in the end-of-turn check.
Keep it as prose only when choosing what to run takes judgment.

## Find what can be decided

Go through the prose rule by rule.
A rule is a candidate when a program could tell, from the files alone, whether it was followed: a tool, command, name, pattern or structure that is right or wrong wherever it appears.
A rule earns a place in `checks/rules` only when all of these hold:

1. It is a habit, not an accident: name the pattern a model writes by default and why it does.
2. It is wrong here for a reason this project has.
3. The build accepts it; otherwise the build already reports it.
4. A program decides it with almost no false alarms.

Start with lessons marked `proven`, and with prose agents follow by doing the same mechanical thing every time.
A rule that needs judgment, such as a way of speaking, stays prose.

## Build the check

Pick the strongest mechanism the rule allows, in this order:

1. A structure that makes the mistake impossible, such as a type, a schema or a build step.
2. A rule in the project's `checks/rules` with a `fix`, when the right form is certain, as in `npm` to `pnpm`: `playbook-lint --fix` rewrites every case, and the language server and the pipeline's lint show the agent the rewrite to make.
3. A rule in the project's `checks/rules` that reports it, when the fix needs judgment; `playbook-lsp` while editing and `nix flake check` in the pipeline's lint run every rule there.
4. A step in a verification pipeline, when the rule is about whether the change works, not how it is written.

Write the mechanism without tool, product or project names where the lesson allows, so it applies to work that looks nothing like where it was learned.
Match the cause, not the surface: a rule that bans one phrase is a symptom check; a rule that catches the construction behind the phrase is the lesson.
The message is what the agent reads in the moment, so it says why the usual pattern is wrong here and what to do instead.
The language server shows only `message`, never `note`, so the message carries all of it in two or three sentences.
Find the node kinds with `ast-grep run --lang <language> --debug-query=ast -p '<snippet>' /dev/null` before writing the pattern.
Fix every existing case in the same change; a rule that cannot start clean is not ready.

## Test it

Add `valid` and `invalid` cases in the project's `checks/tests`, taken from the shape of the real work, including near misses that look like the mistake but are not.
Write the `invalid` case in the form a model would naturally write it, and the `valid` case in the project's form.
Rule tests ignore `files:` and `ignores:`, so check a rule limited to some paths with a probe file in a matching path and a scan, then delete the probe.
Then `nix flake check` passes, the rule fires on the mistake and nowhere else, its fix produces the right form, and no existing rule's message now contradicts it.
When the change replaces or retires a check, run the old and new over the same code and report what each catches that the other misses; lock it in only when every difference is intended.

## Retire what no longer steers

When the agents move to a new model, or the design a rule protects changes, read the project's rules again.
Delete a rule whose habit no longer appears or whose reason no longer holds, with its tests; a short list that steers beats a long one that remembers.

## Remove the prose

Delete the prose the check now carries, in the same change.
Where a lesson record covers it, set its status to `extracted` and list the mechanism's files in `mechanism`.
Open the change for review by someone other than this session.

## Send it home

End the run by showing the person what it applied: each check, what prose it replaced, and what it rewrote.
Include every change to a copy of a playbook rule and every rule switched off; `playbook-rules status` lists them as `modified` and `off`.
Say which of them you think would help every project, and why; with the person's approval, send each through `playbook-request-feature`.
Decide where each belongs first:

- **The project itself:** a mechanism that reads this project's layout or a framework it is built on, such as how its modules are named or grouped, stays here as the project's adapter; send only the contract it plugs into, and only once a second project would use it unchanged.
- **The playbook itself:** the lesson holds across kinds of work, such as how comments or instructions behave.
- **A template:** the lesson only applies to one kind of project, such as which package manager a Node project uses; it ships in that template as a starting point the project then owns.
