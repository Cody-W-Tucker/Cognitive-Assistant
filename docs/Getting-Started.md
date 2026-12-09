# Getting Started

## Dev shell

```bash
nix develop
```

Run every command below from the repo root inside this shell. For its
packages and dependencies, see [Nix Packaging](Nix-Packaging-and-Distribution.md#dev-shell).

## Model configuration (bootstrap stages)

Bootstrap stages call models through `core/llm.py` (`complete()`: one prompt
in, one text reply out). Configuration comes from the environment; a `.env`
file found by searching from the working directory upward is loaded automatically.

| Variable | Meaning |
| --- | --- |
| `<PROVIDER>_API_KEY` | Required for each provider a stage uses |
| `<PROVIDER>_MODEL` | Model override (defaults are in `core/llm.py`) |
| `<PROVIDER>_MAX_OUTPUT` | Max output tokens (default 128000) |

`<PROVIDER>` is `ANTHROPIC`, `OPENAI` or `XAI`. Anthropic is the default
provider for every stage. `build-prompts` additionally drafts with xAI and
OpenAI, so it needs all three keys; so does `health-check`.

The improvement runtime does not use these variables. It talks to one
OpenAI-compatible endpoint configured with `CA_LLM_*` variables; see
[Improvement Loop](Improvement-Loop.md).

## First build

```bash
python -m core list-profiles
python -m core --profile existential health-check
python -m core --profile existential ask-questions
python -m core --profile existential build-prompts
python -m core --profile operational ask-questions
python -m core --profile operational build-prompts
python -m core update          # skills, tool specs, translation layer, alignment spec
```

Each stage checks its requirements first (API keys, input files) and exits 1
with a list of what is missing before making any model call. See the
[CLI reference](CLI-and-Command-Reference.md) for every command.

## Health check

`python -m core --profile <name> health-check` makes no model call. It checks:

- every prompt template the profile declares, plus the alignment prompts,
  exists, is non-empty and parses as a `str.format` template with keyword
  placeholders only;
- the profile's `questions.csv` exists and it declares QMD collections;
- every stage module imports;
- all three provider API keys are set and the `anthropic` / `openai` packages
  import;
- `qmd` is on `PATH`.

## Verification

Run the deterministic checks from a clean worktree:

```bash
nix develop --command nix flake check
```

Then drive the workflow that changed and record what users would observe:

- [Bootstrap, SOUL, journal and operator workflows](decisions/python-scenarios.md)
- [SOUL activation and recovery](decisions/soul-recovery-scenario.md)
- [Improvement runtime and replay](decisions/node-scenarios.md)

Use a disposable `CA_HOME` and sample inputs. Do not load or approve `.envrc`;
live provider calls and real session data require separate authorization.

These checks run locally in the No Mistakes pipeline (`project ship`).
GitHub Actions does not rerun them: the `Playbook PR gate / No Mistakes`
check on each pull request only confirms the branch went through that
pipeline.

For profile wiring, run `python -m core list-profiles` and the health check
for each listed profile. In a dev shell without credentials, the following
checks imports and prompts without contacting a provider:

```bash
for profile in existential operational; do
  XAI_API_KEY=health-check-placeholder ANTHROPIC_API_KEY=health-check-placeholder \
    OPENAI_API_KEY=health-check-placeholder python -m core --profile "$profile" health-check
done
```
