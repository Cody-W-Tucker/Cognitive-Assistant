---
name: situation-compass
description: Use when a `next` card asks you to draft, research, or semantically compile a situation compass.
---

## Steps
Run `python -m core next --stage situations`; the card Prompt is your instruction. Dispatch the requested direction subagent and, after direction research, dispatch a separate compass-compile subagent with the `compass-compile.md` prompt. Never hand-assemble or grade the compass in the main agent. The compiler must check semantic fit, rewrite findings, assign statuses, and record grade plus grade_reason in an appended superseding record. Then run `python -m core doctor --stage situations`. Return situation IDs, grade and reason, and gate result.
