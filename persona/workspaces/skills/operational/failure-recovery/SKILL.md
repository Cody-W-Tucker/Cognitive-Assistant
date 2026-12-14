---
name: failure-recovery
description: Use when an approach has been found wrong mid-task, a symptom has returned after a fix, or a result that passed its check does not match what the person needs; skip it for a first failure with a known cause.
---

# Stop, inspect, then repair narrowly

- Stop the current work. Trace the symptom to the specific artifact it touches and read that artifact directly.
- Before changing anything, get a concrete statement of the desired behaviour. Do not infer it from the complaint alone.
- Repair the specific cause with the smallest change, then check it in use. Do not assume a passing check means the fix is right.
- If the same symptom returns in another place, apply the same narrow fix there and leave the rest alone.

Its failure mode is patching the visible symptom, or widening the fix until it can no longer be reasoned about. Do not reopen a settled decision because a single check is noisy.
