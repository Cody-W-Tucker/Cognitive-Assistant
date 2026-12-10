# Workspaces and Generated Artifacts

CA keeps two kinds of output in two places:

- **Bootstrap artifacts** live in the repo under `workspaces/` and are
  committed (except raw data). The flake ships them.
- **Runtime state** lives under CA home and never enters the repo.

## In the repo: `workspaces/`

```text
workspaces/
  existential/
    data/                                  gitignored
      questions_with_answers_qmd_<ts>.csv  ask-questions
    artifacts/
      human_profile.md                     build-prompts
      profile_candidate_<provider>.md      build-prompts (per-provider drafts)
  operational/
    data/                                  gitignored
      intake/                              raw exports (extract_ai_data.sh)
      ready/<source>/*.jsonl               ingest-corpus
      questions_with_answers_qmd_<ts>.csv  ask-questions
    artifacts/
      human_profile.md, profile_candidate_<provider>.md
      tool_specs/{memory,tasks}.md         build-tool-specs
  skills/<group>/<slug>/SKILL.md           build-skills, imports (see Skills-System.md)
  alignment/artifacts/
    INTERACTION_POSTURE.md, SOUL.md        build-translation-layer
    alignment_spec.md                      build-alignment-spec
```

Profile paths come from `LayerProfile` properties in `core/config.py`; the
skill store and alignment paths from `core/paths.py`.

## Runtime state

The shared `core/paths.py` helpers resolve CA home (`$CA_HOME`, default
`$XDG_DATA_HOME/cognitive-assistant`) and support atomic writes and JSONL
ledgers. The only runtime state is the situation ledger,
`<ca_home>/ledger/situations.jsonl` (see
[Situations and Compass](Situations-and-Compass.md)).

## Consumers

The flake exposes bootstrap artifacts as `lib.artifacts.*`
(see [Nix Packaging](Nix-Packaging-and-Distribution.md)).
