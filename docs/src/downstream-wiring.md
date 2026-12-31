# Connect a project or system

Downstream repositories consume only the pieces of Cognitive-Assistant they need through its root Nix flake, keeping personal state and generated products out of this library.

```mermaid
flowchart LR
    flake["Root flake"]
    system["System configuration"]
    prompts["Prompts repository"]
    shell["Research or evaluation shell"]
    langfuse["Langfuse and interview operations"]
    flake -->|"exports harness modules and plugins"| system
    flake -->|"exports artifact and context builders"| prompts
    flake -->|"exports standalone CLIs"| shell
    system -->|"wires harnesses through"| langfuse
    prompts -->|"publishes versions with"| langfuse
```

| Part | How it's set up now | Lives in |
| --- | --- | --- |
| Root flake | Exposes packages, checks, formatter and library helpers for supported systems. It forwards only `packages.langfuse` from its `kiwari` input. | [flake.nix](../../flake.nix) |
| Harness integration modules | Supply operational skills, harness plugins and the OpenTelemetry collector. | [harness/](../../harness/) |
| Context and persona builders | Turn repository prompts and compiled artifacts into downstream Nix outputs. | [context.nix](../../harness/context.nix), [artifacts.nix](../../persona/artifacts.nix) |
| Langfuse publisher | Pushes prompt, skill and bot profile versions and runs after merges. | [push.py](../../langfuse/push.py), [after-merge.sh](../../langfuse/after-merge.sh) |
| Interview operations | Provide the CLI, MCP server and OpenCode plugin for interviews. | [interview/](../../interview/), [driver/](../../persona/driver/) |

## What each consumer gets

| Downstream consumer | What it wires in |
| --- | --- |
| **System configuration (NixOS / Home Manager)** | Operational skills (`research`, `experiment`, `capability`, `boundary`), Langfuse plugins for OpenCode and Pi, the OpenTelemetry collector normalizer, the OpenCode interview plugin and the `experiment` / `ca-research` CLIs. |
| **Prompts repository** | Artifact and context builders that turn your published `SOUL.md`, skills, bot profiles and harness context intents into Nix outputs, plus `langfuse-push` and `after-merge` for version publishing. |
| **Research or evaluation shell** | Standalone CLIs for `ca`, `interview`, `ca-research`, `experiment`, `memory-observe` and `mode-radar`. |

Projects wanting starter templates or lint rules take them directly from [kiwari](https://github.com/Cody-W-Tucker/kiwari). Delivery commands come from Kata, not from a `project` package forwarded here.
