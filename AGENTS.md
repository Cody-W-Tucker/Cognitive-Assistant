# Agent Guidelines for Cognitive-Assistant

Full documentation for the Cognitive-Assistant project is in `docs/` (index:
`docs/README.md`).

## Layout

The repo runs inside an agent harness and never becomes one (see `STRATEGY.md`).
The harness agent gathers and presents context and does all model work through
the skills in `workspaces/skills/workflow/` (`persona-interview`,
`situation-compass`, `persona-compile`). The Python CLI only keeps the
situation ledger (storage and evidence grade) and runs `doctor`, which tells
the agent what is missing or stale and which skill to run next. Do not add
model calls, session or harness-store readers, external-service integrations,
schedulers, or generation stages here; express new work as a skill, and add
code only for deterministic bookkeeping or checks `doctor` can report.

```
core/                 CLI (cli.py), situation ledger (situations.py), doctor (doctor.py),
                      profile registry (config.py), paths (paths.py), skill validation
                      (skill_engine.py)
workspaces/<name>/    data/ (gitignored, interview notes) and artifacts/ per profile
workspaces/skills/    the skill store; workflow/ holds the skills that run the project
workspaces/alignment/ SOUL, interaction posture, alignment spec (compiled, stamped)
checks/               Playbook rules, rule fixtures, and encoding check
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
evidence enters the repo only as situation records (`python -m core situation
add`). No harness gets special treatment: skills name capabilities, never one
harness's tools.

**Profiles:** each profile is declared once in `core/config.py` as a
`LayerProfile` (workspace paths derive from its name, plus the required
`human_profile.md` headings `doctor` checks). Shared locations (skill store,
alignment artifacts, CA home) are in `core/paths.py`. To add a profile, declare
and register it there, then teach `persona-interview` and `persona-compile`
its headings and outputs. See `docs/Layer-Profiles.md`.

## Making changes

Pick the route before writing any repository file. No explicit direct-to-main authorization means the pull request route, and its worktree is created before the first write.

- **Pull request (default):** `project start <branch>` creates a worktree from the latest default branch. Do every edit and commit there, never in the primary checkout, because `project ship` refuses to run in it. Submit the committed branch with `project ship "<what the person asked for>"`, or `project ship --intent-file <path>` when the intent needs a paragraph: the request in the person's words plus the decisions made along the way. No Mistakes owns the review, the checks and the PR; an expired wait is not a failure, so reattach with `project ship` and no arguments. Bring every `ask-user` finding back to the person and share the PR link at `checks-passed`. `project status` prints the PR's head, the commits the pipeline added, and the finish command for that head. Merge only when they authorize it: `project finish <PR-number> <full reviewed head SHA>` squash-merges that exact head, removes the worktree and its branch, and fast-forwards the primary checkout.
- **Direct to the default branch:** only when the person says so. Run the project's lint before committing, and do not push; the person runs whatever update or deploy comes next.
