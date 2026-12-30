# Outline a project

A project interview works out what you want from a project, feature or larger goal before anyone plans or builds it.
Unlike a persona interview, it records the project itself: why it matters, what you want, what is out, and what done looks like.

```mermaid
flowchart LR
    person["You"] -->|"states what you want"| skill["Project interview skill"]
    chat["Chat agent"] -->|"uses the same operations over MCP"| mcp["MCP interview server"]
    skill -->|"runs each situation through"| loop["Shared interview loop"]
    skill -->|"checks a larger outline with"| worker["Fresh worker"]
    worker -->|"predicts your answer"| skill
    skill -->|"lands the outline in"| outline["Project outline"]
    loop -->|"reads and writes cases"| engine["Interview engine"]
    mcp -->|"serves core interview operations"| engine
```

| Part | How it's set up now | Lives in |
| --- | --- | --- |
| Project interview skill | Guides the outline interview and writes the final outline where the repository or person keeps it. | [SKILL.md](../../.agents/skills/project-interview/SKILL.md) |
| Shared interview loop | Runs case, account, lesson, compass, blind prediction and compare steps. | [SKILL.md](../../.agents/skills/interview/SKILL.md), [loop.py](../../interview/loop.py) |
| Interview engine | Stores project cases under `$CA_HOME`, scoped by working directory, and serves operations over CLI and MCP. | [interview/](../../interview/) |
| OpenCode interview plugin | Runs interview operations inside OpenCode. | [persona/driver/](../../persona/driver/) |

## Running the interview

Ask your agent to interview you about a project, or to pick up, check or revise an earlier outline. A chat agent that speaks MCP, such as Hermes, can run it the same way; see [Shape your persona](persona-interview.md) for that access.
It first reads what already answers its questions: earlier outlines, the project's vision and decisions, open issues, code and your past notes.
It tells you in a sentence or two what it thinks you already want, then asks about the most important gap instead of anything it could look up.

Questions come one at a time, in your own words rather than yes-or-no lists.
They follow what matters now and who it is for, the features you want in their order of importance, and the qualities you would protect when two good things conflict.
You also name what is out, what done would let you see or do, and what stays undecided, which the interview leaves open rather than filling in for you.

The conversation stops when a new answer would no longer change what gets built first.
A small feature may need only one or two questions.

## Resuming an outline

An unfinished interview survives across sessions, scoped to the project or goal it belongs to.
Starting again resumes that project's case instead of repeating answered ground or appending your answers to another project's outline.

## Your outline

The result is a short outline of about a page, in your language, with a reason behind every point.
Anything the agent inferred is marked as an assumption, and implementation plans and technology choices stay out unless you made them.

For one project, the outline lands where that repository already keeps its vision or plans, updating an existing outline rather than adding a second one.
For a goal spanning projects, it becomes a note in your notes that links the projects it touches.
Your answers and working notes stay private; where private interview state lives is described under [Shape your persona](persona-interview.md).

You see the outline and say what is wrong or missing, and corrections go into the outline before anything is recorded from it.

## Checking a larger outline

On a larger project, where building the wrong thing would be costly, you may choose a blind check of the outline.
A fresh worker sees only the outline and predicts your answer to a hard choice it should settle, without seeing what you say.
If the prediction misses, the outline is revised from your answer and at most one more choice is tried from the revised outline.

You are told where the outline is and what is still undecided when the interview closes.
