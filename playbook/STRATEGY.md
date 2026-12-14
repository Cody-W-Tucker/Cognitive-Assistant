# playbook Strategy

## Vision

<!-- vision: author-approved 2026-12-09 -->

`playbook` exists so that a lesson that costs real work in one project turns into real value in all the others.
It serves anyone who works with agents, alone or as a company, and the agents themselves.
It is a starter template of deterministic checks and verification pipelines, and four skills that run the loop.
It owns exactly one thing: the loop that turns a hard-won lesson into a mechanism and carries it to the next project.

### The flywheel

Today the person carries the load: they watch the agent, notice what is off, and add another instruction.
The instructions pile up until the agent cannot apply them all, and they conflict in ways the person cannot see.
The playbook reverses that load.
A lesson that matters becomes something deterministic: a check, a style rule, a linter, a language server diagnostic.
The agent works freely and hears from the lesson only when its work does not fit, as a correction in the moment: not that way, this way.
Developers and their agents just do the work, with the easiest experience the project can give them.
A person or team whose job is the flywheel decides when to run the skills, and steers every project from one place: the playbook, which takes in the lessons each project sends back.
One person may hold both roles, but an agent never does in one session, because an agent reviewing what it just did only restates it.

### The starter template

Every project opts into a starter template of checks and verification pipelines that fit how agents are best used today.
It ships each check with what puts it in front of the agent: a language server, a linter, a harness plugin, and a short skill on using them.
It stays small, because everything an agent carries costs attention in every session, so it holds only what applies nearly everywhere.
The playbook is the floor, not the ceiling: it supplies a small baseline for routine work and the tools to turn a project's own lessons into checks.
The playbook keeps the canonical starter rules and their tests by language, and runs them from the version a project locks, so the project tracks only its choices about them, never their text.
A project names the languages whose baseline it takes, switches off any rule with a reason, and takes a copy of a rule it wants to change, which from then on is its own.
Moving the lock brings the baseline's changes with it, never overrides a rule the project switched off or took, and shows the project when a rule it took changed upstream.
It changes as models change, in the smallest steps: each change or retirement branches from the current check and is compared against it before it is locked in, and again whenever a later change touches it.

### Evaluate

Evaluate looks past the corrections a person makes to the intent they could not put into words.
Word counts, banned phrases and rewritten copy are symptoms; the lesson underneath may be a company-wide way of speaking.
The signals are in the work: an agent corrected for the same thing twice, a reasoning trace that says "I have to remember to...", an instruction that keeps being broken.
Evaluate runs every few weeks, not every night, so friction has time to pile up; a person often fixes a thing silently four to eight times before saying anything.
It works on the project it is run from and reads only that project's work.
It runs on its own, finding the traces, memory and history kept for the project instead of waiting to be told where to look or what was noticed.
Each lesson it finds ships at once as prose in the project's agent instruction files and skills, so the next session already carries it; the next evaluation proves it, rewrites it or retires it.
Every trace carries the project and the playbook version, so a lesson's effect on cost, speed and corrections shows after it ships.
A lesson stays until the work shows it no longer matters, even when its payoff is too slow to measure.

### Extract

Extract works in the project where a lesson was learned: it takes every rule in the project's prose that a program could decide, turns it into a check that reports or rewrites the mistake, and deletes the prose.
Only what needs judgment stays prose, such as a way of speaking, loaded only where it applies.
A mechanism is system-level, not a one-off check on surface data.
The mechanism is written without tool names, so it applies to work that looks nothing like where it was learned and makes broad refactors across a whole system possible.
The playbook keeps each lesson's origin and when it stops applying, so whoever adopts it can judge whether it fits.
In the project, the mechanism stands on its own: every piece is tested against the rest, and what cannot stand without its explanation in a comment or prompt is cut.
A check's message says why the usual pattern is wrong here, so the agent fixes the cause instead of working around the check.
At the end of a run, Extract shows what it applied and which new or changed checks could help other projects.
With the person's approval, those go back to the playbook as feature requests with the lesson, the check, and the tests that show what it catches.
The playbook incorporates what transfers into its starter baseline and leaves project-specific choices with the project.

### Adopt

Adopt points the project at the starter rules that fit its work; what the project tracks of them is its choices, and its own rules are what it learned.
A project adopts the approach whole, when its owners take it on; one-off work in someone else's project follows that project's rules.
Moving an existing project over includes reviewing every comment and instruction already in it, keeping what becomes a mechanism and dropping the rest.
A lesson with no version for a kind of work is a gap the next project of that kind fills and sends back, from code to copy and back again.

### Verify

Verification is not left to what a model learned in training.
Verify decides what proves a change right in this project and builds that check: right for this commit, and right against the whole project.
It works like a compiler, not a test suite: it evaluates the change against the whole project, and if anything broke, the agent gets a follow-up telling it to fix it.
The strongest check uses the change the way its user would: when a project declares the system it runs on, the agent builds a copy sized for the job and drives it like a person.
A server configuration is tried in a throwaway virtual machine, a website in a real browser at real screen sizes, and a client automation against a sample run of its inputs.
This is verification driven by the user's experience, and it replaces piles of agent-written tests that clutter a project without proving the change was right.
The code is the map: each language's own tools show what depends on what, so nothing restates that.
What they cannot show is a root, something nothing in the project uses because its user is outside it: a service a phone reaches, a command a person runs, an entry point another program calls.
A root that is not obvious declares the need it serves: the experience its user has, named beside the code that serves it.
A need is what Verify drives, so a scenario checks an experience someone relies on instead of a suite proving a feature exists because it was added.
A workaround names the need it keeps, so once its breakage stops reproducing it is undone and that need is driven again.
The agent that does the work never approves it, and public copy, spending and sending wait for a person.

### Scope

The playbook works on projects kept in Git on NixOS systems.
It ships what the loop needs to reach the agent and read the work, the harness plugins, MCP servers and end-of-turn hooks, and the tracing, memory and session-search tools, as home-manager modules a system configuration installs once for every project.
It integrates outside tools that give the loop a place it lacks, such as somewhere to keep judgment that loads only where it applies.
Each starts on trial: a project it fits is offered it, it is set up in its own session, and once it has been used the person settles it, with what that taught about where it applies, or retires it.
It is open and free to use; the value lies in steering a system with it, not in its code.
It is portable: it carries mechanisms, origins told without private details, and versions any project can install.
It holds itself to its own lessons: its skills and template pass its own checks.

A change aligns when it turns the loop, uncovers the intent under a correction, replaces a standing instruction with a correction in the moment, verifies a change against the whole project the way its user would meet it, or changes a check in a small step it can compare against the last.
A change should be resisted when it adds a rule without an origin, or asks an agent to run the flywheel in the same session as its work.
