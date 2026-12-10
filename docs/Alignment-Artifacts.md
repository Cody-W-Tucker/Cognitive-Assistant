# Alignment Artifacts

The cross-profile stages sit above both layer profiles. They read every
profile's output and write to `workspaces/alignment/artifacts/` (paths in
`core/paths.py`). Their prompts are in `profiles/alignment/prompts/`, which is
not a profile: it has no questions, workspace or `--profile` value.

| Artifact | Built by | Role |
| --- | --- | --- |
| `INTERACTION_POSTURE.md` | `build-translation-layer` | Third-person description of the counterpart the agent should be; grounds the SOUL |
| `SOUL.md` | `build-translation-layer` | The bootstrap SOUL: first-person orchestrator constitution (persona, core truths, boundaries, mode detection, voice) |
| `alignment_spec.md` | `build-alignment-spec` | Personalized artifact verification checklist |

## Translation layer (`build-translation-layer`)

`core/translation_layer_creator.py`, two model calls:

1. **Posture.** Every registered profile's `human_profile.md`, each wrapped in
   `<profile_source layer="...">`, fills `interaction_posture_seed.md`
   (`{profile_sources}`) and produces `INTERACTION_POSTURE.md`.
2. **SOUL.** The same sources and the new posture fill `soul_seed.md`
   (`{profile_sources}`, `{interaction_posture}`) and produce `SOUL.md`.

Requires `build-prompts` to have run for every profile. The generated files
are committed; the bootstrap SOUL is never edited by the runtime.

## Alignment spec (`build-alignment-spec`)

`core/alignment_spec.py` answers: what makes an artifact production-ready for
this person?

1. Every `SKILL.md` in `workspaces/skills/` is wrapped as
   `<skill group="..." source_profile="..." name="...">` and substituted into
   `seed.md` (`{skills_content}`).
2. One model call returns the personalized middle: a fixed 10-item checklist
   (clear purpose, defined scope, grounded claims, gaps acknowledged, success
   criteria, efficient structure, internal consistency, matches the request,
   precise language, self-contained), each item with "Satisfied when",
   "Failed when" and "Fix" cues drawn from the skills.
3. A static preamble (the verifier role) and postamble (scoring and output
   format) from `core/alignment_spec.py` are wrapped around it. Replies under
   200 characters are rejected.

The verifier scores each item PASS / WEAK / FAIL and returns SHIP (all pass,
or one minor weak), TIGHTEN (weak items with corrections, no fail) or REWORK
(any fail, or compounding weak items).

The SOUL and posture are not inputs to the spec; skills are the
personalization source. Regenerate the spec whenever the skill store changes.
Downstream consumers get it through the flake as
`lib.artifacts.alignment.spec`.

## Regeneration order

```bash
python -m core --profile existential ask-questions
python -m core --profile existential build-prompts
python -m core --profile operational ask-questions
python -m core --profile operational build-prompts
python -m core update   # skills, tool specs, translation layer, alignment spec
```
