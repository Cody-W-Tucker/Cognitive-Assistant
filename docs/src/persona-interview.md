# Shape your persona

A persona interview captures how you think, decide and work so your guidance survives model upgrades instead of vanishing into ad-hoc prompts.

## Running the interview

Ask your agent to start, resume or replay your persona interview from your prompts repository. Instead of marching through a static questionnaire, the interview works situation by situation through a shared loop that recalls real examples, drafts a lesson and checks where that lesson stops applying.

When history already shows a lesson's boundary, the interview records it without asking a hypothetical. Otherwise it asks one sharp edge question and uses a fresh worker to test whether the lesson predicts your actual choice.

A chat agent that speaks MCP, such as Hermes, can run the interview the same way and record held lessons in the same ledger. That setup hides building, publishing and the blind-test operations. It gives the chat agent no access to files under `$CA_HOME`. It tells you that building continues in a coding session in your prompts repository.

## Resuming across sessions

Open cases, interview notes and ledgers survive across sessions. Starting a new chat picks up the open case right where you left off instead of repeating answered ground.

## Where private and public data live

This repository holds only the stateless method. Everything personal stays separated into two places:

| Location | Holds |
| --- | --- |
| `$CA_HOME` | Private interview notes, evidence ledgers, draft compiles and blind-test records. Back this up; it cannot be rebuilt from git. |
| Your prompts repository | Finished public-by-choice `SOUL.md`, skills, agent context intents and specialist bot profiles, with no personal names or private details. |

## How it's built

- [Persona interview skill](../../.agents/skills/persona-interview/SKILL.md)
- [Shared interview loop skill](../../.agents/skills/interview/SKILL.md)
- [Interview engine](../../interview/)
- [Persona core CLI](../../persona/core/)
- [Profile prompts](../../persona/profiles/)
