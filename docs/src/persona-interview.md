# Shape your persona

A persona interview is one optional way to capture how you think, decide and work, so your guidance survives model upgrades instead of vanishing into ad-hoc prompts. Most learning comes from ordinary work, where successes and corrections show preferences in real decisions without forcing an interview.

```mermaid
flowchart LR
    person["You"] -->|"starts, resumes or replays"| skill["Persona interview skill"]
    work["Ordinary work"] -->|"successes and corrections become evidence, with no interview forced"| skill
    skill -->|"runs each situation through"| loop["Shared interview loop"]
    skill -->|"drafts prompts and records evidence"| core["Persona core CLI"]
    chat["Chat agent"] -->|"calls search and call over MCP"| mcp["MCP interview server"]
    mcp -->|"serves core interview operations"| loop
    loop -->|"reads and writes cases"| store["Interview store"]
    core -->|"keeps notes, ledgers and drafts under"| home["$CA_HOME"]
    chat -->|"saves your verbatim answer"| store
```

| Part | How it's set up now | Lives in |
| --- | --- | --- |
| Persona interview skill | Learns from ordinary work and the optional interview conversation, records held lessons as persona evidence, and routes each lesson to one owner. | [SKILL.md](../../.agents/skills/persona-interview/SKILL.md) |
| Shared interview loop | Runs case, account, lesson, compass, blind prediction and compare steps. | [SKILL.md](../../.agents/skills/interview/SKILL.md), [loop.py](../../interview/loop.py) |
| Interview engine | Stores cases, notes, evidence and situations under `$CA_HOME` and serves operations over CLI and MCP. | [interview/](../../interview/) |
| Persona core CLI | Compiles drafts, runs blind and confirmation tests, records adjustments and publishes finished artifacts. | [persona/core/](../../persona/core/) |
| Profile prompts | Supply existential and operational questionnaires and drafter prompts. | [persona/profiles/](../../persona/profiles/) |
| MCP interview server | Lets a chat agent search and call the shared interview operations without build, test or publish. | [mcp.py](../../interview/mcp.py), [cli.py](../../interview/cli.py) |
| OpenCode interview plugin | Runs interview operations inside OpenCode. | [persona/driver/](../../persona/driver/) |

## Running the interview

Ask your agent to start, resume or replay your persona interview from your prompts repository. Instead of marching through a static questionnaire, the interview works situation by situation through a shared loop that recalls real examples, drafts a lesson and checks where that lesson stops applying.

When history already shows a lesson's boundary, the interview records it without asking a hypothetical. Otherwise it asks one sharp edge question and uses a fresh worker to test whether the lesson predicts your actual choice.

A chat agent that speaks MCP, such as Hermes, can run the interview the same way and record held lessons in the same ledger. That setup hides building, publishing and the blind-test operations. It gives the chat agent no access to files under `$CA_HOME`. It tells you that building continues in a coding session in your prompts repository.

## Learning from ordinary work

Ordinary successes and corrections are the main evidence. A repeated correction names the situation, its scope and any counterevidence before it becomes guidance, and conflicting evidence narrows the scope or stays open instead of being averaged away. When existing evidence settles the lesson, no question is forced.

Each lesson gets one owner matched to its kind: enduring values in `SOUL`, general expectations in shared harness instructions, situational procedure in skills, local convention in project instructions, and mechanical rules in checks or automation. Guidance reaches the receiving agent before the relevant decision through the lightest existing mechanism, scoped so other projects' preferences stay out. Later real work decides whether it stays: guidance that does not reduce repeat corrections, or that harms accepted work, is revised or removed.

## Resuming across sessions

Open cases, interview notes and ledgers survive across sessions. Starting a new chat picks up the open case right where you left off instead of repeating answered ground.

## Where private and public data live

This repository holds only the stateless method. Everything personal stays separated into two places:

| Location | Holds |
| --- | --- |
| `$CA_HOME` | Private interview notes, evidence ledgers, draft compiles, blind-test records and confirmation records and snapshots. Back this up; it cannot be rebuilt from git. |
| Your prompts repository | Finished public-by-choice `SOUL.md`, skills, agent context intents and specialist bot profiles, with no personal names or private details. |
