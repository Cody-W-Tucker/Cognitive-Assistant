# Alignment Artifacts

`persona-compile` writes shared artifacts under
`workspaces/alignment/artifacts/`:

| Artifact | Purpose |
| --- | --- |
| `INTERACTION_POSTURE.md` | Describes the counterpart the agent should be |
| `SOUL.md` | Persona-level decoding rubric |
| `alignment_spec.md` | Personalized artifact verification guidance |

The same compile produces declared profile skills and operational tool specs.
Each shared artifact ends with a stamp from `python -m core doctor --stamp`.
The stamp represents both human profiles and eligible ledger entries; doctor
reports missing or stale outputs. Use `persona-compile` to replay them.

Downstream flakes can consume these through `lib.artifacts.alignment` and
`lib.artifacts.operational.toolSpecs`; see
[Nix Packaging](Nix-Packaging-and-Distribution.md).
