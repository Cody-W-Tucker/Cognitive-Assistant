# Profiles

The repository separates the process from its delivered results:

- `.agents/skills/` contains the skills that run the interview, evidence, compass, compile, and enhancement loop.
- `persona/profiles/<name>/` contains committed process material: questionnaires, ensemble draft and synthesis prompts, compile prompts, and the profile's intent.
- `persona/workspaces/` contains delivered artifacts and gitignored working data. See [Workspaces](../workspaces/README.md).

The profile READMEs preserve the purpose and ideals behind each profile: [alignment](alignment/README.md), [existential](existential/README.md), and [operational](operational/README.md).

## Ensemble compile

`python -m core compile prepare --profile <name>` builds a draft prompt using the profile's `prompts/initial_template.md`; independent drafter subagents use it to produce candidate profiles. Use different providers where practical so the drafts are meaningfully independent. Then `python -m core compile synthesize --profile <name>` prepares a synthesis prompt from the candidates. A synthesis subagent compares them and produces the profile, using a 2-of-3 agreement as the default threshold when three candidates are available. The CLI prepares inputs and records runs; the harness skills conduct the model work.

Use `ca-workflow plan` to get the current workflow event, and
`python -m core card <id>` to claim a worker prompt. Run
`python -m core doctor --stage <stage>` to report the gate result.
See [Layer Profiles](../docs/Layer-Profiles.md).

Workflow card prompts live in `persona/profiles/workflow/`; the Python card builders fill their placeholders from profile data and ledger state.
