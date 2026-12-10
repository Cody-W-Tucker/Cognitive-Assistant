# Workspaces and Artifacts

```text
workspaces/
  <profile>/
    artifacts/human_profile.md       interview source
    artifacts/tool_specs/            compiled operational specs
    data/                             gitignored interview notes
  skills/<category>/<slug>/SKILL.md   workflow and profile skills
  alignment/artifacts/
    SOUL.md
    INTERACTION_POSTURE.md
    alignment_spec.md
```

Profile content and compiled artifacts live in the repository. Runtime
situation records live separately at `$CA_HOME/ledger/situations.jsonl`;
`CA_HOME` defaults under `$XDG_DATA_HOME/cognitive-assistant`.

The profile interview notes are local data, not compiled inputs. Run
`python -m core doctor` to see missing or stale profile, skill, tool-spec and
alignment outputs. See [Situations and Compass](Situations-and-Compass.md).
