# Prompt templates

These templates are process material used by the compile workflow. `initial_template.md` is the independent-drafter prompt; `{context}` is filled by `python -m core compile prepare`. `ensemble_synthesis_template.md` is the synthesis prompt; `{candidate_profiles}` is filled by `python -m core compile synthesize`. The remaining prompt files guide synthesis and profile-specific compilation.
