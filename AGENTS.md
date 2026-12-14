# Agent Guidelines for Cognitive-Assistant

Full documentation for the Cognitive-Assistant project is in `docs/` (index:
`docs/README.md`).

## Layout

The repo runs inside an agent harness and never becomes one (see `persona/STRATEGY.md`).
The harness agent runs the loop through `.agents/skills/`: `persona-workflow`
runs the PsychoScript workflow driver, delegates bounded work to subagents, and
gates each stage with `doctor`. The Python CLI makes no model calls. It keeps
evidence and situation ledgers, prepares and synthesizes ensemble compile runs,
renders the alignment spec, reviews and diffs shipped skills, and reports stage
health.

```
core/                 CLI, evidence/situation ledgers, compile prep, alignment rendering,
                      skill review, stage-gated doctor
.agents/skills/       loop skills: orchestrator and bounded stage skills
profiles/<name>/      committed prompts, questionnaires, and process material
profiles/workflow/    reusable prompts for CLI-generated workflow cards
workspaces/<name>/    delivered artifacts and gitignored local data
workspaces/skills/    shipped skills; workflow/ holds shipped skills only
workspaces/alignment/ delivered SOUL, interaction posture, alignment spec
checks/               Playbook rules, rule fixtures, and encoding check
playbook/             the operational layer, moved from dev-templates with its history;
                      its own flake, AGENTS.md and checks govern it until it joins the
                      root flake
```

Two profiles are registered: `existential` and `operational`.

Runtime state (the situation ledger) lives under CA home (`$CA_HOME`, default
`$XDG_DATA_HOME/cognitive-assistant`), never in the repo. `$CA_REPO` points
the CLI at a checkout. See `docs/Workspaces-and-Generated-Artifacts.md`.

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

**Dependencies:** the CLI is stdlib-only Python; keep it that way.

**Sessions and context:** the repo reads no harness sessions. Skills tell the
harness agent to search sessions and notes with whatever its harness provides;
evidence is recorded with `python -m core evidence add` and linked from
situations with `python -m core situation add`. No harness gets special
treatment: skills name capabilities, never one harness's tools.

**Profiles:** each profile is declared once in `core/config.py` by name and
paths. Shared locations (skill store, alignment artifacts, CA home) are in
`core/paths.py`. To add a profile, declare and register it there, add its
process material under `profiles/`, and update relevant `.agents/skills/`
guidance. See `docs/Layer-Profiles.md`.

## Making changes

Pick the route before writing any repository file. No explicit direct-to-main authorization means the pull request route, and its worktree is created before the first write.

- **Pull request (default):** `project start <branch>` creates a worktree from the latest default branch. Do every edit and commit there, never in the primary checkout, because `project ship` refuses to run in it. Submit the committed branch with `project ship "<what the person asked for>"`, or `project ship --intent-file <path>` when the intent needs a paragraph: the request in the person's words plus the decisions made along the way. No Mistakes owns the review, the checks and the PR; an expired wait is not a failure, so reattach with `project ship` and no arguments. Bring every `ask-user` finding back to the person and share the PR link at `checks-passed`. `project status` prints the PR's head, the commits the pipeline added, and the finish command for that head. Merge only when they authorize it: `project finish <PR-number> <full reviewed head SHA>` squash-merges that exact head and fast-forwards the primary checkout; then remove the PR's worktree and branch as it says, once they hold nothing the PR lacks, and ask the person if they do.
- **Direct to the default branch:** only when the person says so. Run the project's lint before committing, and do not push; the person runs whatever update or deploy comes next.
