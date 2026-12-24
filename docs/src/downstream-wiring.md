# Connect a project or system

Downstream repositories consume only the pieces of Cognitive-Assistant they need through its root Nix flake, keeping personal state and generated products out of this library.

## What each consumer gets

| Downstream consumer | What it wires in |
| --- | --- |
| **System configuration (NixOS / Home Manager)** | Operational skills (`research`, `experiment`, `capability`, `boundary`), Langfuse plugins for OpenCode and Pi, the OpenTelemetry collector normalizer, the OpenCode interview plugin and the `experiment` / `ca-research` CLIs. |
| **Prompts repository** | Artifact and context builders that turn your published `SOUL.md`, skills, bot profiles and harness context intents into Nix outputs, plus `langfuse-push` and `after-merge` for version publishing. |
| **Research or evaluation shell** | Standalone CLIs for `ca`, `interview`, `ca-research`, `experiment`, `memory-observe` and `mode-radar`. |

Projects wanting starter templates, lint rules or the `project` shipping pipeline take them directly from [dev-templates](https://github.com/Cody-W-Tucker/dev-templates).

## How it's built

- [Root flake outputs](../../flake.nix)
- [Harness integration modules](../../harness/default.nix)
- [Context builder](../../harness/context.nix)
- [Persona artifact builder](../../persona/artifacts.nix)
- [Repository strategy](../../STRATEGY.md)
