# Agent Guidelines for Cognitive-Assistant

Full documentation for the Cognitive-Assistant project is in `docs/` (index:
`docs/README.md`).

## Layout

The repo runs inside an agent harness and never becomes one (see `STRATEGY.md`).
Gathering and presenting context is done by the harness agent through skills;
the Python code is a bootstrap pipeline parameterized by a layer profile plus
deterministic bookkeeping (the situation ledger). The learning loop runs
downstream: do not add session readers, schedulers, model-calling loops, or
harness-specific integration here.

```
core/                 bootstrap pipeline and CLI (config.py, paths.py, llm.py, stage modules,
                      situations.py for the situation ledger)
profiles/<name>/      profile-specific inputs (questions.csv as raw material, prompts/)
profiles/alignment/   prompts for the cross-profile stages (not a profile)
workspaces/<name>/    data/ (gitignored) and artifacts/ per profile
workspaces/skills/    the skill store (workflow/persona-interview and
                      workflow/situation-compass drive the project from a harness)
workspaces/alignment/ bootstrap SOUL, interaction posture, alignment spec
checks/               Playbook rules, rule fixtures, and encoding check
```

Two profiles are registered: `existential` and `operational`.

Runtime state (the situation ledger) lives under CA home (`$CA_HOME`, default
`$XDG_DATA_HOME/cognitive-assistant`), never in the repo. See `docs/Workspaces-and-Generated-Artifacts.md`.

## Verification

The turn check evaluates the flake when a turn ends, and the No Mistakes lint
runs `nix flake check` (`playbook-lint`, the ASCII check, Ruff and
ShellCheck); do not run them yourself to check your work. Drive the affected
[workflow scenarios](docs/Getting-Started.md#verification) independently.
Report what was driven and what could not be verified. Do not load or approve `.envrc`.
Keep project decisions in `docs/decisions/` and operator contracts in the
corresponding `docs/` page.

## Code Style

**Imports:** Standard library -> third-party -> local. Use absolute imports.

**Type hints:** Required for function parameters and return values.

**Naming:** snake_case for functions/variables, PascalCase for classes,
UPPER_CASE for constants.

**Configuration:** Environment variables for secrets (.env):
`<PROVIDER>_API_KEY` / `_MODEL` / `_MAX_OUTPUT` for bootstrap stages
(`core/llm.py`).
**Sessions and context:** the repo reads no harness sessions. Skills tell the
harness agent to search sessions and notes with whatever its harness provides;
evidence enters the repo only as situation records (`python -m core situation
add`). No harness gets special treatment: skills name capabilities, never one
harness's tools.
All layer-specific behavior is declared once in `core/config.py` as a
`LayerProfile` and looked up by name; its paths derive from its name. Shared
locations (skill store, alignment artifacts, CA home) are in `core/paths.py`.
Don't add new per-layer scripts; extend a profile.

**Stages:** each stage module exposes `requirements(...)` (a list of missing
configuration) and `async build(...)`; `core/cli.py` runs them through
`_run_stage`.

**Adding a profile:** Add a `LayerProfile(...)` instance in `core/config.py`,
register it via `register_profile`, and create `profiles/<name>/`
(questions.csv, prompts/). `workspaces/<name>/` is created on first write.
See `docs/Layer-Profiles.md`.

## Making changes

Pick the route before writing any repository file. No explicit direct-to-main authorization means the pull request route, and its worktree is created before the first write.

- **Pull request (default):** `project start <branch>` creates a worktree from the latest default branch. Do every edit and commit there, never in the primary checkout, because `project ship` refuses to run in it. Submit the committed branch with `project ship "<what the person asked for>"`, or `project ship --intent-file <path>` when the intent needs a paragraph: the request in the person's words plus the decisions made along the way. No Mistakes owns the review, the checks and the PR; an expired wait is not a failure, so reattach with `project ship` and no arguments. Bring every `ask-user` finding back to the person and share the PR link at `checks-passed`. `project status` prints the PR's head, the commits the pipeline added, and the finish command for that head. Merge only when they authorize it: `project finish <PR-number> <full reviewed head SHA>` squash-merges that exact head, removes the worktree and its branch, and fast-forwards the primary checkout.
- **Direct to the default branch:** only when the person says so. Run the project's lint before committing, and do not push; the person runs whatever update or deploy comes next.
