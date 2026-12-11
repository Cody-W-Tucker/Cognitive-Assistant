---
name: situation-compass
description: Use when a `next` card asks you to create, compile, or set aside a situation compass, or to record a viability verdict.
---

## Steps
The card Prompt is your instruction and its `Author:` ID goes on every record you add. A create card makes you a producer: draft at grade 0 with `open_questions`. A compile or viability card makes you a verifier: you judge records you did not write, and the CLI rejects your record if your author ID produced them. The compiler checks semantic fit, rewrites findings, sets every direction `found` or `none found`, and records grade, grade_reason, and open questions (required below grade 2) in an appended superseding record, or sets the situation aside with a reason. The viability verifier records `viable`, or `not_yet` with gaps phrased as questions. Then run `python -m core doctor --stage situations`. Return IDs, grades or verdict, reasons, open questions, and gate result.
