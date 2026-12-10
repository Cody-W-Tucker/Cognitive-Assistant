---
name: persona-compile
description: Compile profile evidence and graded situations into the persona artifacts when they are missing, stale, or due for replay.
category: workflow
source_group: cognitive-assistant
compatibility: opencode
---

## When To Use
Use when profile evidence or the situation ledger should be compiled into SOUL, interaction posture, profile skills, tool specs, or the alignment spec. The user can request a targeted update or a "full replay" for a new model.

## Do Not Use
Do not use this to interview the person, gather situation evidence, or run the downstream learning loop. Do not create fault inventories: the persona is a positive decoding rubric. Do not privilege a harness or its tools.

## Compile
1. Run `ca doctor` or `python -m core doctor` first. Repair only missing or stale artifacts it reports; do a full replay only when asked. Never compute hashes yourself.
2. Read both `workspaces/existential/artifacts/human_profile.md` and `workspaces/operational/artifacts/human_profile.md`. Run `ca situation handoff` or `python -m core situation handoff`; use only items graded 2 or higher, and cite the ledger ID for every change they drive.
3. Read the relevant prompt reference in `references/`. Treat placeholders in legacy prompt material as directions to read the named inputs, not as templating.
4. Compile in dependency order: `INTERACTION_POSTURE.md`, then `SOUL.md` using both profiles and the posture; skills for each declared slug; operational tool specs; then `alignment_spec.md` from the whole skill store. Reference files contain declared slugs, tool contracts, and alignment scoring/output requirements.
5. Keep generated skill metadata: `name`, `source_group`, `source_profile`, and `compatibility: opencode`. Preserve useful profile-derived metadata and required skill structure. The declared skills reference is authoritative; no need to inspect `core/config.py`.
6. Where the harness supports subagents, assign independent artifacts to separate workers; otherwise compile sequentially. The posture precedes SOUL in either case.
7. Finish by running `ca doctor --stamp` or `python -m core doctor --stamp`. Replace any existing `<!-- ca-compiled: ... -->` stamp in SOUL.md, INTERACTION_POSTURE.md, and alignment_spec.md with its printed stamp, so each file carries exactly one stamp as its last line. Then rerun doctor and confirm the outputs are current.

## Replay
A full replay rebuilds every artifact from both profiles and the eligible ledger handoff. Preserve ledger IDs as provenance for changes they motivate. The same process supports moving to a new model without losing the reason behind prior edits.
