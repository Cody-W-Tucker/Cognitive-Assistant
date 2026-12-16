# Alignment cues compilation

Profile: {profile}

Build the cues fresh from the current sources. Read `$CA_HOME/workspaces/alignment/artifacts/SOUL.md` and `INTERACTION_POSTURE.md`, both `human_profile.md` files under `$CA_HOME/workspaces/existential/artifacts/` and `$CA_HOME/workspaces/operational/artifacts/`, and the complete skill store.

Run `python -m core alignment-spec skeleton --output {cues}` to write an empty cue file. An existing cue file or alignment spec is a format reference only: carry over none of its checks, cues, fixes, or skill assignments.

For each checklist item, fill `check` with what to verify, `satisfied` and `failed` with concrete cues, `fix` with a concise correction, and `skills` with the relevant slugs from the skeleton's skill list. Take what counts as satisfied or failed from the current sources, preferring the more recent and more specific evidence where they conflict. Keep the JSON structure and all ten items intact.

Then run `python -m core alignment-spec build --cues {cues}`. The CLI renders the verifier preamble, checklist, coverage table, scoring and output format, and stamp; do not write those sections or edit the generated spec by hand.

Return one line only: the path you wrote, or the error that stopped you.
