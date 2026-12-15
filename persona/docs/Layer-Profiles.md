# Layer Profiles

Profiles describe the process and its intended outcomes. The process material lives in [`persona/profiles/`](../profiles/README.md), delivered profiles live in `persona/workspaces/<name>/artifacts/human_profile.md`, and the `persona-interview` skill runs the workflow. See the [existential](../profiles/existential/README.md), [operational](../profiles/operational/README.md), and [alignment](../profiles/alignment/README.md) intent documents.

The registered profiles are `existential` and `operational`. The interview skill and its worker cards conduct the work; the CLI keeps deterministic records and `doctor` reports which process gate is next. Use `python -m core doctor` to inspect status.

## Add a profile

1. Declare and register the profile in `persona/core/config.py`.
2. Add process material and intent under `persona/profiles/<name>/`.
3. Add its delivered artifact location under `persona/workspaces/<name>/` as needed.
4. Update the card prompts in `persona/profiles/workflow/` where the profile changes a worker's job.
5. Run the applicable workflow scenario. See [Workspaces](Workspaces-and-Generated-Artifacts.md).
