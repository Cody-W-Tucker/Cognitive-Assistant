# Profiles

The repository separates the process from its delivered results:

- `.agents/skills/persona-interview/` is the persona consumer of the shared interview loop; see [Skills](../../docs/src/persona/skills.md) for the skill inventory.
- `persona/profiles/<name>/` contains committed process material: questionnaires, ensemble draft and synthesis prompts, compile prompts, and the profile's intent.
- `$CA_HOME/workspaces/` contains the artifacts being built; finished ones are published to the prompts repository. See [Workspaces](../../docs/src/persona/workspaces.md).

The profile READMEs preserve the purpose and ideals behind each profile: [alignment](alignment/README.md), [existential](existential/README.md), and [operational](operational/README.md).

## Ensemble compile

`python -m core compile prepare --profile <name>` builds a draft prompt using the profile's `prompts/initial_template.md`; independent drafter subagents use it to produce candidate profiles. Use different providers where practical so the drafts are meaningfully independent. Then `python -m core compile synthesize --profile <name>` prepares a synthesis prompt from the candidates. A synthesis subagent compares them and produces the profile, using a 2-of-3 agreement as the default threshold when three candidates are available. The CLI prepares inputs and records runs; worker cards direct the model work.

The `persona-interview` skill runs each situation through the shared
interview loop; see [Getting Started](../../docs/src/persona/getting-started.md).
Workers receive their instructions in the self-contained card prompt issued
through `persona_worker`. Run `python -m core doctor --stage <stage>` to
report the gate result. See [Layer Profiles](../../docs/src/persona/layer-profiles.md).
