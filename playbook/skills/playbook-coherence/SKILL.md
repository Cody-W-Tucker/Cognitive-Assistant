---
name: playbook-coherence
description: Read this project's rules as one body, the way a lawyer reads a code of law, and find where they cannot all hold, point nowhere, describe a project that no longer exists, or drift away from what the project is for. Runs every few weeks or after a run of rule changes, never in the session that wrote the rules.
disable-model-invocation: true
---

# Coherence

Instructions pile up until they conflict in ways nobody can see from one file.
Coherence reads every rule the project gives its agents together and finds where they do not fit: two rules that cannot both be followed, a pointer to a place nothing establishes, a fact about the project that stopped being true, a run of rules with no reason the project still holds.
The guardrails show the path by what they forbid; this skill checks that the path they leave open is the one the project's vision describes.
For a whole run on the playbook itself, read `references/example-playbook.md` before you start.

## Before you start

If this session wrote or changed any of the rules you are about to read, tell the person to start a new session and run this skill again there, and stop.

Gather the corpus: the vision or strategy, every agent instruction file (nested ones and template copies included), every skill and its references, the lesson records, the messages of the rules the project runs (its own and taken copies in `checks/rules`, plus the playbook baseline `checks/playbook.yml` names with its `off` reasons, all listed by `playbook-rules status`), any update notes, and any section a tool seeds into instruction files.
List it in the report with each file's length, so the person sees what was read.

## Read for each kind of fault

Each kind is found a different way; use the way that sees it.

| Fault | How to find it |
| --- | --- |
| A reference that points nowhere: a file, command, subcommand, flag, skill, lesson, rule or section that does not exist | Take every name the prose puts in backticks and resolve it against the tree, the commands' own usage, and what the project's tools create in a project that adopts them |
| A reference broken later | For each one that points nowhere, find the change that removed its target with `git log -S`; a removal that left its references behind is the commonest cause |
| A pointer with no antecedent, such as "where the project records decisions" | Follow it into every situation the rule applies in: each template, a project that adopts the rules into existing files, the section a tool seeds; it fails if one of them establishes nothing |
| A rule that states a fact about the project, such as what is committed or what a template includes | Check the fact against the tree |
| Two rules that cannot both be followed, conflicting definitions, a condition that can never hold, conflicting figures | Two independent readings, below |
| A run of rules that has drifted from the vision | The pointedness pass, below |

Work from the words: quote the exact span and give the file and line of every site, so anyone can open it and check.
A fault is never something you remember; open the file.

## Two independent readings

Only reading can see that two rules clash.
Start two subagents that share nothing but this list of fault kinds and the corpus list, each told to read the whole corpus in a different order and to report every fault with its sites, exact quotes, the situation where it bites, and whether it is strong (it changes who must do what or leaves a rule unworkable) or a slip (the meaning is still clear).
Neither sees the other's report.
A first pass that returns one or two findings over a large corpus has not read it all; send it back to go file by file.

Keep a finding when both readings report it, or when one does and the tree or a second method confirms it.
Drop the rest, and say how many were dropped.

## Pointedness

Find the clauses where the vision says what a change aligns with and what it should resist.
Tag each rule with the clauses it serves directly, or none.
Report:

- each "aligns" clause and how many rules serve it, so a thin one shows;
- each "resist" clause and the rule that enforces it, or that none does;
- every stretch of consecutive rules that serves no clause, and which faults sit in it: rules written before the vision, or for a project that has since changed, collect faults there.

A rule that serves nothing is not wrong by that alone; the person decides whether it carries a reason the vision should name or should go.

## Report

Give the person one table: each confirmed fault with its kind, strength, sites, quotes, how it was confirmed, and the smallest edit that resolves it.
Mark the faults whose fix is a choice, such as which of two rules wins, and ask; do not pick.
Then the pointedness counts and the stretches that serve nothing.

Fix what the person approves in one change through the project's delivery route, each fault resolved where the rule lives.
A fault that a check could find every time from the files alone goes to `playbook-extract` as a candidate instead of staying a reading.
Do not build a solver or a controlled vocabulary for the rules: tried on the playbook, model-typed rules never shared enough terms for one to compare them.

## Prove it

Every confirmed fault quotes exact words at sites that open to them, and names its second confirmation.
After the change, rerun every pass that confirmed a fixed fault over the corpus; the faults it fixed no longer appear.
