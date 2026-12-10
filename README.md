# Cognitive-Assistant

Cognitive-Assistant is a persona-level translation layer between a person and
whatever model they work with. It keeps the reasons behind each persona and
prompt change, so what a person taught their agents survives the next model.
What the project is for, and how to judge a change against it, is in
[STRATEGY.md](STRATEGY.md).

## How it runs

Cognitive-Assistant runs inside your agent harness; it is not one. Point any
harness that loads Agent Skills at `workspaces/skills/` (or the flake's
`lib.artifacts.skills`) and ask your agent to:

- **interview you** (`persona-interview` skill): an agent-led, resumable
  interview that writes `workspaces/<profile>/artifacts/human_profile.md` as a
  positive decoding rubric;
- **record a situation** (`situation-compass` skill): the agent gathers North,
  West, East and South evidence with its own search tools and subagents, then
  appends a graded record with `python -m core situation add`;
- **hand off the loop**: `python -m core situation handoff` prints the
  above-the-bar situations as a prompt for whatever agent runs the learning
  loop downstream.

The bootstrap stages below turn the profiles into the SOUL, interaction
posture, skills, tool specs and alignment spec.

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
# (add --skip-prompts when human_profile.md is interview-written; see docs/Getting-Started.md#first-persona)
python -m core update [--skip-prompts]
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

`build-translation-layer` reads both profile artifacts and produces the
interaction posture and SOUL:

```text
workspaces/skills/<profile>/<skill-name>/SKILL.md
workspaces/alignment/artifacts/INTERACTION_POSTURE.md
workspaces/alignment/artifacts/SOUL.md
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

## Verification

```bash
nix develop --command nix flake check
```

For changes that affect what users do or see, drive the relevant
[workflow scenarios](docs/Getting-Started.md#verification) with disposable state.
