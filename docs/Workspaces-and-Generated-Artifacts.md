# Workspaces and Generated Artifacts

The repository keeps process, workflow, and delivered outputs separate:

- [`profiles/`](../profiles/README.md) holds committed questionnaires, prompts, and profile intent. See the [existential](../profiles/existential/README.md), [operational](../profiles/operational/README.md), and [alignment](../profiles/alignment/README.md) READMEs.
- `.agents/skills/` holds the skills that run the process.
- `workspaces/` holds delivered artifacts and local data:

```text
workspaces/
  <profile>/
    artifacts/human_profile.md
    data/                             gitignored interview notes
  skills/<category>/<slug>/SKILL.md   delivered skills
  alignment/artifacts/
    SOUL.md
    INTERACTION_POSTURE.md
    alignment_spec.md
```

Operational tool skills are delivered at `workspaces/skills/tools/<tool>/SKILL.md`. Runtime situation records live separately at `$CA_HOME/ledger/`; `CA_HOME` defaults under `$XDG_DATA_HOME/cognitive-assistant`.

Interview notes at `workspaces/<profile>/data/persona-interview-notes.md` are a sequence of entries, each beginning with a `## ` heading; a heading ending `(hypothetical)` marks an answer to a hypothetical question. Optional `### Follow-up` subsections belong to the surrounding entry. An entry is complete when evidence overlaps it and the coverage ledger records the questionnaire rows it substantively answered, or when the coverage ledger records an explicit `--none` entry for it (skip, refusal, or procedural aside, which needs no evidence).

Use `python -m core doctor` to see missing or stale outputs and the next process gate. See [Situations and Compass](Situations-and-Compass.md).
