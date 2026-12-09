# Cognitive-Assistant

Cognitive-Assistant is a persona-level translation layer between a person and
whatever model they work with. It keeps the reasons behind each persona and
prompt change, so what a person taught their agents survives the next model.
What the project is for, and how to judge a change against it, is in
[STRATEGY.md](STRATEGY.md).

## Current implementation

The code here is the first implementation and predates that vision. It builds
a bootstrap persona from two questionnaire-driven layer profiles
(`existential` and `operational`) and runs an improvement loop over agent
sessions inside this repo. The vision replaces the questionnaire with an
agent-led interview built as skills, and hands the learning loop to whatever
harness runs the agent. Until that lands, the sections below document what
runs today.

## Nix Flake Outputs

Skills are unified under `workspaces/skills` and exposed in two downstream skill
shapes, alongside translation-layer and alignment outputs:

| Output                                               | Purpose                                                   |
| ---------------------------------------------------- | --------------------------------------------------------- |
| `lib.artifacts.skills.files.<skill-name>`            | Flat skill content keyed by skill name                    |
| `lib.artifacts.skills.names`                         | Available skill names                                     |
| `lib.artifacts.skills.categorized`                   | Categorized skill tree shaped as `<category>/<skill>/...` |
| `lib.artifacts.alignment.spec`                       | Generated alignment spec                                  |
| `lib.artifacts.alignment.translationLayer`           | Generated translation-layer orchestrator soul (SOUL.md)   |
| `lib.artifacts.alignment.interactionPosture`       | Generated interaction posture (INTERACTION_POSTURE.md) |
| `lib.artifacts.operational.toolSpecs.{memory,tasks}` | Operational tool specs                                    |

## Downstream Usage

```nix
{ pkgs, inputs, ... }:

let
  cognitive = inputs.cognitive-assistant;
  system = pkgs.stdenv.hostPlatform.system;
  artifacts = cognitive.lib.artifacts;
  operational = artifacts.operational;
  alignment = artifacts.alignment;
in
{
  # Categorized Hermes-style skill tree: <category>/<skill>/SKILL.md.
  environment.etc."hermes/skills".source = artifacts.skills.categorized;

  # Operational profile tool specs.
  programs.opencode.tools = {
    memory = builtins.readFile operational.toolSpecs.memory;
    tasks = builtins.readFile operational.toolSpecs.tasks;

  };

  # Generated alignment spec.
  environment.sessionVariables.ALIGNMENT_SPEC = "${alignment.spec}";
}
```

## Regeneration Workflow

The repo runs as one unified pipeline parameterized by a layer profile
(`existential` or `operational`) for profile-specific build steps. Model and
provider setup is in [docs/Getting-Started.md](docs/Getting-Started.md).

```bash
# Existential profile
python -m core --profile existential ask-questions
python -m core --profile existential build-prompts
python -m core --profile existential build-skills

# Operational profile
python -m core --profile operational ingest-corpus
python -m core --profile operational ask-questions
python -m core --profile operational build-prompts
python -m core --profile operational build-skills
python -m core --profile operational build-tool-specs

# Cross-profile / shared commands
python -m core enhance-skill
python -m core build-translation-layer
python -m core build-alignment-spec
python -m core review-queue [--dry-run]   # refill the Langfuse review queue

# Everything after ask-questions, for every profile
python -m core update
```

Question answering retrieves from configured QMD collections. Existential uses
`Journal` and `Personal`; operational uses `Base`, `Consulting`, and `Customers`.
Raw source notes are not copied into this repository.

`build-skills` reads the profile's `human_profile.md` and writes only to
`workspaces/skills/<profile>/<skill-name>/SKILL.md`, removing skills in that
profile folder that the profile no longer declares. Cross-system consumers
should read skills only from `workspaces/skills` or `lib.artifacts.skills.*`,
not from profile artifact directories. Imported skills live under purpose
categories such as `workspaces/skills/workflow/<skill-name>/SKILL.md`.

`build-translation-layer` reads both profile artifacts plus the runtime
lineage and produces the interaction posture and the bootstrap SOUL:

```text
workspaces/skills/<profile>/<skill-name>/SKILL.md
workspaces/alignment/artifacts/INTERACTION_POSTURE.md
workspaces/alignment/artifacts/SOUL.md
workspaces/alignment/artifacts/absorbed.json
```

## Alignment Spec

The alignment command sits above both profiles. It reads unified skills from
`workspaces/skills` and writes a personalized production-readiness checklist.

```bash
# Build the spec (requires build-skills to have been run)
python -m core build-alignment-spec
```

Regenerate the spec whenever skills change. See
[docs/Alignment-Artifacts.md](docs/Alignment-Artifacts.md) and
[`profiles/alignment/README.md`](profiles/alignment/README.md).

## Living SOUL and Improvement Loop

This in-repo loop is the part the vision moves downstream (see
[STRATEGY.md](STRATEGY.md)); it is documented here because it still runs.

The repo builds the bootstrap SOUL. What Hermes runs is the living SOUL under
CA home (`$CA_HOME`, default `$XDG_DATA_HOME/cognitive-assistant`): the
bootstrap plus experience records learned from real sessions.

```bash
python -m core improve-run                   # analyze sessions, propose records (TTY)
python -m core improve-apply                 # review; accepted records rebuild the living SOUL
python -m core soul status                   # generations and verdicts
```

See [docs/Improvement-Loop.md](docs/Improvement-Loop.md) and
[docs/Living-SOUL.md](docs/Living-SOUL.md). The full docs index is
[docs/README.md](docs/README.md).

## Verification

```bash
nix develop --command nix flake check
```

For changes that affect what users do or see, drive the relevant
[workflow scenarios](docs/Getting-Started.md#verification) with disposable state.
