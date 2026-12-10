# Layer Profiles

Profiles are static metadata in `core/config.py`; each declares its name,
required `human_profile.md` headings, supported tools and generated skill slugs.
Paths derive from the profile name under `workspaces/<name>/`.

The registered profiles are `existential` and `operational`. The doctor checks
that required headings exist and contain meaningful content. `persona-interview`
creates profile content; `persona-compile` produces the declared skills and,
for operational, tool specs.

## Add a profile

1. Declare a `LayerProfile` in `core/config.py` and register it.
2. Create `workspaces/<name>/` as needed; the expected profile artifact is
   `artifacts/human_profile.md`.
3. Keep interview headings aligned with `required_headings`, and declare
   desired generated skills and supported tools.
4. Update persona-interview and persona-compile guidance for the new profile.
5. Run `python -m core list-profiles` and `python -m core doctor --profile <name>`.

Profile workspaces are created on first write. See
[Workspaces](Workspaces-and-Generated-Artifacts.md).
