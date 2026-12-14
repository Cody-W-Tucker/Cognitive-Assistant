# Alignment Profile

Alignment process prompts and intent are maintained here. The alignment
profile is a cross-profile synthesis layer, not a registered CLI profile.

The harness compile stage produces `INTERACTION_POSTURE.md` and `SOUL.md`
before the CLI renders `alignment_spec.md`. Run
`python -m core alignment-spec skeleton` to create editable cue JSON, then
`python -m core alignment-spec build --cues FILE` to validate and render the
spec. See [Alignment Artifacts](../../docs/Alignment-Artifacts.md) and
[Getting Started](../../docs/Getting-Started.md).
