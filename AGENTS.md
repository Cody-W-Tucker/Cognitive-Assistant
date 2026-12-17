# Agent Guidelines for Cognitive-Assistant

The documentation is one book in `docs/src/`, with its pages listed in `docs/src/SUMMARY.md`.
Read `docs/AGENTS.md` before editing a page.

This repository holds the methods and operations for creating, evaluating and
improving how agents work. It does not hold generated products: the playbook
product lives in `dev-templates`, personal harness configuration in the system
configuration, and persona artifacts in a public-by-choice prompts repository. It
consumes `dev-templates` as its `playbook` flake input for its own development,
forwarding only the narrow integration packages `langfuse` and `project` and
providing `turn-check` for its own use; the rest of the playbook product stays
downstream.

## Layout

The repo runs inside an agent harness and never becomes one (see `STRATEGY.md`).
The `persona-interview` skill runs the PsychoScript workflow driver and delegates
bounded work to subagents, whose instructions come from `python -m core card <id>`;
`doctor` gates each stage. The Python CLI makes no model calls. It keeps
evidence and situation ledgers, prepares and synthesizes ensemble compile runs,
renders the alignment spec, reviews shipped skills, and reports stage health.

```
persona/core/         CLI, evidence/situation ledgers, compile prep, alignment rendering,
                      skill review, stage-gated doctor
.agents/skills/       repository skills: persona-interview, research, experiment, and
                      playbook-* method skills
persona/profiles/     each profile's prompts, questionnaire and intent
persona/worker-prompts/  instructions the CLI fills into worker cards
persona/artifacts.nix  turns a prompts repository into flake outputs
persona/driver/       workflow driver
langfuse/             Langfuse client and tooling: pushes prompt/skill versions after a
                      merge, runs `experiment.py` and `memory.py`, and builds harness
                      attribution plugins
docs/                 the manual: persona, reference and decision pages
harness/              reusable harness integration glue and evaluation hooks
checks/               checks for this repository
playbook/             guidance for creating and improving a playbook (its skills live in
                      .agents/skills/); read its AGENTS.md before changing it
```

The root flake exposes Cognitive-Assistant's outputs and the narrow integration
packages it needs from `dev-templates`. The `playbook` input supplies the
playbook tools used for this repository's own development; run them as
`nix run --inputs-from . playbook#<tool>`, and run Cognitive-Assistant's own
tools as `nix run .#<tool>`. Keep the three integration points explicit (`langfuse`
and `project` forwarded from `dev-templates`, and `turn-check` provided for this
repository's own use) and do not add other product re-exports.

Two profiles are registered: `existential` and `operational`.

Runtime state (the situation ledger) lives under CA home (`$CA_HOME`, default
`$XDG_DATA_HOME/cognitive-assistant`), never in the repo. `$CA_REPO` points
the CLI at the person's public prompts repository, where finished artifacts are
published, and defaults to the current directory. Nothing compiled for a person is committed here. See `docs/src/persona/workspaces.md`.

## Verification

The turn check evaluates the flake when a turn ends, and the No Mistakes lint
runs `nix flake check` (`playbook-lint`, the ASCII check, Ruff and
ShellCheck); do not run them yourself to check your work. Drive the affected
[workflow scenarios](docs/src/persona/getting-started.md#verification) independently.
Report what was driven and what could not be verified. Do not load or approve `.envrc`.
Keep project decisions in `docs/src/decisions/` and operator contracts in the
corresponding `docs/src/` page.

## Code Style

**Imports:** Standard library -> third-party -> local. Use absolute imports.

**Type hints:** Required for function parameters and return values.

**Naming:** snake_case for functions/variables, PascalCase for classes,
UPPER_CASE for constants.

**Dependencies:** the CLI is stdlib-only Python; keep it that way.

**Sessions and context:** the repo reads no harness sessions. Skills tell the
harness agent to search sessions and notes with whatever its harness provides;
In the root development shell, evidence is recorded with `python -m core evidence add` and linked from
situations with `python -m core situation add`. No harness gets special
treatment: skills name capabilities, never one harness's tools.

**Profiles:** each profile is declared once in `persona/core/config.py` by name and
paths. Shared locations (skill store, alignment artifacts, CA home) are in
`persona/core/paths.py`. To add a profile, declare and register it there, add its
process material under `persona/profiles/`, and update the card prompts in
`persona/worker-prompts/`. See `docs/src/persona/layer-profiles.md`.

## Making changes

Pick the route before writing any repository file. No explicit direct-to-main authorization means the pull request route, and its worktree is created before the first write.

- **Pull request (default):** `project start <branch>` creates a worktree from the latest default branch. Do every edit and commit there, never in the primary checkout, because `project ship` refuses to run in it. Submit the committed branch with `project ship "<what the person asked for>"`, or `project ship --intent-file <path>` when the intent needs a paragraph: the request in the person's words plus the decisions made along the way. No Mistakes owns the review, the checks and the PR; an expired wait is not a failure, so reattach with `project ship` and no arguments. Bring every `ask-user` finding back to the person and share the PR link at `checks-passed`. `project status` prints the PR's head, the commits the pipeline added, and the finish command for that head. Merge it yourself at `checks-passed`, without asking: the person has authorized that for this repository. First read every commit the pipeline added, and wait while an `ask-user` finding is open or the person asked to review. `project finish <PR-number> <full reviewed head SHA>` squash-merges that exact head and fast-forwards the primary checkout; then remove the PR's worktree and branch as it says, once they hold nothing the PR lacks, and ask the person if they do.
- **Direct to the default branch:** only when the person says so. Run the project's lint before committing, and do not push; the person runs whatever update or deploy comes next.
