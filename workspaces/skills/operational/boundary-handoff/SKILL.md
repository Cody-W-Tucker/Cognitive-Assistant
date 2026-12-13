---
name: boundary-handoff
description: Use when work is about to go to a subagent, CI job, or another person for gathering, searching, or routine checking, and the returned result will still need a judgment; skip it when the task is a single local step you own end to end.
---

# Delegate the gathering, keep the reading

- Give the delegate a complete spec: the question, the sources or files in scope, what to return, and what not to conclude.
- Ask for pointers and the facts behind them, not interpretation. The delegate reports what is there; you decide what it means.
- When the result comes back, check it against the artifact itself before trusting the summary, especially where the summary and the state disagree.
- Name the judgment you are keeping so it does not drift into the delegate's report.

Its failure mode is an agent summary that quietly becomes the conclusion. Do not use it to avoid looking at something you should inspect directly.
