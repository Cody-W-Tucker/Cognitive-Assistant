# CLI and Command Reference

Entry point: `python -m core [--profile <name>] <command>` (the `ca` Nix
package is the same CLI). `python -m core <command> --help` prints the flags.
The parser lives in `core/cli.py`.

Stages check their requirements before doing anything: a missing API key,
input file or unsupported profile prints `Error: <command>: configuration
issues found` with the list, and exits 1. A stage that fails while running
prints `Error: <command>: <reason>` and exits 1.

## Profile stages (need `--profile`)

| Command | Reads | Writes |
| --- | --- | --- |
| `ingest-corpus` | `workspaces/<p>/data/intake/` | `workspaces/<p>/data/ready/<source>/*.jsonl`, `ready/preprocessing_manifest_<ts>.json` |
| `ask-questions` | `profiles/<p>/questions.csv`, QMD collections | `workspaces/<p>/data/questions_with_answers_qmd_<ts>.csv` |
| `build-prompts` | newest answers CSV | `workspaces/<p>/artifacts/human_profile.md`, `profile_candidate_<provider>.md` |
| `build-skills [--bio PATH]` | `human_profile.md` (or `--bio`), existing skills | `workspaces/skills/<p>/<slug>/SKILL.md` |
| `build-tool-specs [--bio PATH]` | `human_profile.md`, seed specs in `profiles/<p>/prompts/` | `workspaces/<p>/artifacts/tool_specs/*.md` |
| `health-check` | prompts, questions, environment | nothing |

- `ingest-corpus` is only enabled for profiles with `has_corpus_ingest`
  (operational); `build-tool-specs` only for profiles with `supported_tools`
  (operational). Other profiles get a configuration error, never a silent
  no-op.
- `ask-questions` fails closed: if QMD is missing, returns nothing, or reports
  an index older than 14 days or a missing collection, the run stops before
  calling a model. Questions whose model call fails three times stay empty and
  the command exits 1 after saving what it answered.
- `build-prompts` sends the same prompt to xAI, Anthropic and OpenAI, keeps
  each draft as `profile_candidate_<provider>.md`, and has Anthropic merge them
  into `human_profile.md`.
- `build-skills` creates each skill the profile declares on first build and
  refines the existing `SKILL.md` afterwards. It then deletes any directory in
  `workspaces/skills/<p>/` that the profile does not declare; other groups are
  never touched. See [Skills System](Skills-System.md).
- `build-tool-specs` expects exactly the declared tool files back, each with
  `## Mission`, `## Use This Tool For`, `## Decision Rules` and `## Avoid`;
  spec files no longer declared are removed.

## Cross-profile commands

| Command | What it does |
| --- | --- |
| `list-profiles` | Print registered profile names |
| `build-translation-layer` | Build `INTERACTION_POSTURE.md` and `SOUL.md` from both human profiles. See [Alignment Artifacts](Alignment-Artifacts.md) |
| `build-alignment-spec` | Build `alignment_spec.md` from every skill in the store |
| `update [--skip-prompts] [--skip-tool-specs]` | For `--profile` (or every profile): `build-prompts` (unless `--skip-prompts`, which keeps an interview-written `human_profile.md`), `build-skills`, `build-tool-specs` when supported; then `build-translation-layer` and `build-alignment-spec`. Stops at the first failure |
| `enhance-skill [--skill SLUG] [--hermes-path PATH] [--apply]` | Compare store skills with newer Hermes copies, preview the diff, and with `--apply` merge them with a model call |
| `review-queue [--dry-run]` | Refill the Langfuse review queue. See [Projection Experiments](Projection-Experiments.md) |
| `situation template\|add\|list\|show\|handoff` | The situation ledger: print a record skeleton, append a graded compass record, list or show records, print the downstream handoff prompt. No model calls. See [Situations and Compass](Situations-and-Compass.md) |

Output paths for the cross-profile stages are fixed in `core/paths.py`; there
are no `--output` or `--seed-dir` flags.
