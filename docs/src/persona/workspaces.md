# Workspaces and Generated Artifacts

This repository holds the process. The work happens in `$CA_HOME`, and only
finished artifacts reach a person's public prompts repository (public by
choice, so it must not hold names or private details), which takes this one
as a flake input.

| Place | Holds |
| --- | --- |
| This repository | Questionnaires, worker instructions and compile templates ([`persona/profiles/`](../../../persona/profiles/README.md)), the CLI, and the `persona-interview` skill |
| `$CA_HOME` | Notes, ledgers, and every artifact while it is being built |
| The prompts repository | The finished `SOUL.md`, `skills/<slug>/SKILL.md`, all agent context intents, universal and personal (`harness/context.json`, `harness/context/`; legacy root `context.json` and `context/` still supported during the transition; a Nix-only prompts repository may instead declare them in a Nix-generated manifest passed to `langfuse-push`, see [Nix Packaging](../nix-packaging.md)), and specialist bot profiles under `bots/<name>/`, each with its own `SOUL.md` and `skills/<slug>/SKILL.md` |

`$CA_HOME` defaults to `$XDG_DATA_HOME/cognitive-assistant`. Back it up: none of
it can be rebuilt from a repository. `$CA_REPO` names the prompts repository and
defaults to the current directory.

```text
$CA_HOME/
  ledger/                                          append-only records
  cards/                                           filled prompts of subagent cards
  compile/                                         compile runs and their candidates
  blind/outputs/<digest>/                          artifacts each blind run tested
  published.json                                   what was last published, by repository
  workspaces/
    interview/data/persona-interview-notes.md      shared interview notes
    <profile>/data/blind-test-notes.md             see [CLI Reference](cli-reference.md#blind-test)
    <profile>/artifacts/human_profile.md           profile the artifacts are built from
    alignment/artifacts/                           SOUL.md, INTERACTION_POSTURE.md, alignment_spec.md
    skills/<group>/<slug>/SKILL.md                 skills, grouped by what builds them
```

Paths recorded in ledgers, cards, reviews, and compile runs are relative to
`$CA_HOME`. For example, cite
`workspaces/interview/data/persona-interview-notes.md`.

## Publishing

When every gate passes, the workflow copies the SOUL and the skills to the
prompts repository and removes skills the build retired. On the shared-loop
path, `persona_publish` also publishes after a recorded build-scope
`persona_override` accepting that exact built SOUL and skills. A
validation-scope acceptance of a private draft does not authorize publishing
a different build. Files it did not publish, such as a skill written by hand,
are left alone. It refuses to replace
a published file that was edited in the prompts repository: carry the edit into
the build or restore the file, then rebuild and publish again (legacy:
`ca-workflow plan`). Commit the result in the prompts repository.

## Records

Durable corrections and independent artifact reviews are append-only in
`$CA_HOME/ledger/adjustments.jsonl` and
`$CA_HOME/ledger/adjustment-reviews.jsonl`. Active generalized rules are
compile inputs; the resulting profile, alignment artifacts, and skills are
built in the workspace, without copying raw blind-test text into them.
Each blind run's tested artifacts are kept at `$CA_HOME/blind/outputs/<digest>/`
so a repair compile can revise them as its `baseline/`.
See [Persistent adjustments](../decisions/persistent-adjustments.md).

One interview feeds every profile. Its notes at `$CA_HOME/workspaces/interview/data/persona-interview-notes.md` are a sequence of entries, each beginning with a `## ` heading that names every situation root the posed question tested, whichever profiles those situations belong to. Optional `### Follow-up` subsections belong to the surrounding entry. Entries are appended by `persona_record_lesson` in the shared loop (legacy `ca-workflow reply`, and `interview add`/`interview follow-up` for manual maintenance), so the line ranges that evidence, skips, and predictions cite never shift. An entry is filed when any evidence cites it, or when `interview skip` records that it holds nothing to file.

Use `python -m core doctor` to see missing or stale outputs and the next process gate. See [Situations and Compass](situations-and-compass.md).
