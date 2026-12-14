---
name: complexity-reduction
description: Use when a script, check, process, or structure has outlived the problem it was built for, or when a new rule is being proposed for a single observed failure; skip it when the structure is still carrying a live requirement.
---

# Cut what no longer pays for itself

- For each layer, state the observable thing it does now. If nothing in current use depends on it, remove it or narrow it to its original scope.
- Scope a check to the files and behaviour it was meant to cover. A slow or noisy check is often running on the wrong inputs.
- Add a standing rule only after the same specific failure recurs. The rule should name that one failure and nothing broader.
- When a process is being routed around, treat that as the signal to simplify it, not to add more enforcement.

Its failure mode is ceremony that drags and structure nothing has needed yet. Do not strip structure that is currently catching a real, recurring failure.
