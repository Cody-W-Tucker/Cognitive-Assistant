# Alignment Artifacts

Alignment process prompts and intent live under [`persona/profiles/alignment/`](../../../persona/profiles/alignment/README.md); worker card prompts live under [`persona/worker-prompts/`](../../../persona/worker-prompts/README.md); shared artifacts are built under `$CA_HOME/workspaces/alignment/artifacts/`. Only the SOUL is published to the prompts repository; the other two serve the build:

| Artifact | Purpose |
| --- | --- |
| `INTERACTION_POSTURE.md` | Describes the counterpart the agent should be |
| `SOUL.md` | Persona-level decoding rubric |
| `alignment_spec.md` | Personalized artifact verification guidance |

The compile workflow produces these artifacts from the profile materials and skill store. `python -m core alignment-spec skeleton` creates the cues JSON; `python -m core alignment-spec build --cues FILE` renders the checklist and coverage table deterministically. Use `python -m core doctor` to see whether outputs are current.

The posture and SOUL prompts do not prescribe the person's temperament: stance comes from profile evidence, and newer, more specific evidence wins a conflict. Profile skills, tool skills and spec cues are derived fresh at each compile, except a repair recompile which revises the tested baseline copies; a profile skill the current profile no longer supports is removed, and an earlier cue file is a format reference only. See [evidence-derived stance](../decisions/evidence-derived-stance.md) and [Persistent adjustments](../decisions/persistent-adjustments.md).
