# Layer Profiles

Profiles describe the process and its intended outcomes. The process material lives in [`persona/profiles/`](../../../persona/profiles/README.md), compiled profiles live in `$CA_HOME/workspaces/<name>/artifacts/human_profile.md`, and the `persona-interview` skill runs each situation through the shared interview loop. See the [existential](../../../persona/profiles/existential/README.md), [operational](../../../persona/profiles/operational/README.md), and [alignment](../../../persona/profiles/alignment/README.md) intent documents.

The registered profiles are `existential` and `operational`. The `persona-interview` skill runs the shared loop and issues worker cards with `persona_worker`. The CLI keeps deterministic records and `doctor` reports which process gate is next. Use `python -m core doctor` to inspect status.

## Add a profile

1. Declare and register the profile in `persona/core/config.py`.
2. Add process material and intent under `persona/profiles/<name>/`.
3. Its artifacts are built under `$CA_HOME/workspaces/<name>/`.
4. Update the profile prompts in `persona/profiles/<name>/` and the `persona-interview` skill where the profile changes a worker's job.
5. Run the applicable persona workflow scenario. See [Workspaces](workspaces.md).
