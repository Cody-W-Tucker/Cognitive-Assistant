---
name: situation-compass
description: Use when a `next` card asks you to seed situations, compare predictions with the person's answer, compile or set aside a situation compass, or record a viability verdict.
---

## Steps
The card Prompt is your instruction and its `Author:` ID goes on every record you add. A seed card makes you a producer: raise situations with categories and a hypothetical at grade 0. A comparison, compile, or viability card makes you a verifier: you judge records you did not write, and the CLI rejects your record if your author ID produced them. The comparer judges each prediction on the card separately against the part of the answer that speaks to its situation's hypothetical, and records `matched` when it was directionally true, `missed` when it was not, or `void` when the answer does not speak to that situation, each with `python -m core prediction check --author <your author>` and a learning. The compiler places every evidence line in its correct direction, sets each direction `found` or `none found`, grades the compass, and sharpens its hypothetical in an appended superseding record, or sets the situation aside with a reason. The viability verifier tests the settled situations against what is known about the person and records `viable`, or `not_yet` with gaps. Return IDs, verdicts and learnings, grades or verdict, reasons, and gate result.
