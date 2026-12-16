# Workspaces and Generated Artifacts

This repository holds the process. Most of what it produces for a person goes to
their private prompts repository, which takes this one as a flake input.

The notes holding a person's own answers are runtime state and live in `$CA_HOME`,
beside the ledgers that cite them. Set `$CA_HOME` to choose the location, and
back that directory up: none of it can be rebuilt from a repository.

Paths recorded in persona ledgers, cards, reviews, and compile runs are relative
to `persona/`, even when commands run from the checkout root. For example, cite
`workspaces/interview/data/persona-interview-notes.md`; the file on disk is
`$CA_HOME/workspaces/interview/data/persona-interview-notes.md`. `$CA_REPO`
names the prompts repository and defaults to the current directory.

- [`persona/profiles/`](../../../persona/profiles/README.md) holds committed questionnaires, prompts, and profile intent. See the [existential](../../../persona/profiles/existential/README.md), [operational](../../../persona/profiles/operational/README.md), and [alignment](../../../persona/profiles/alignment/README.md) READMEs.
- `.agents/skills/persona-interview/` runs the process.
- `persona/workspaces/`, in the prompts repository, holds delivered artifacts:

```text
persona/workspaces/
  <profile>/
    artifacts/human_profile.md
  skills/<category>/<slug>/SKILL.md   delivered skills
  alignment/artifacts/
    SOUL.md
    INTERACTION_POSTURE.md
    alignment_spec.md
```

Notes in `$CA_HOME`:

```text
$CA_HOME/workspaces/
  <profile>/data/blind-test-notes.md               see [CLI Reference](cli-reference.md#blind-test)
  interview/data/persona-interview-notes.md        shared interview notes
```

Operational tool skills are delivered at `persona/workspaces/skills/tools/<tool>/SKILL.md`. Runtime situation records live separately at `$CA_HOME/ledger/`, and the filled prompts of subagent cards at `$CA_HOME/cards/`; `CA_HOME` defaults under `$XDG_DATA_HOME/cognitive-assistant`.

Durable corrections and independent artifact reviews are append-only in
`$CA_HOME/ledger/adjustments.jsonl` and
`$CA_HOME/ledger/adjustment-reviews.jsonl`. Active generalized rules are
compile inputs; the resulting profile, alignment artifacts, and skills are
delivered in the workspace, without copying raw blind-test text into them.
Each blind run's tested artifacts are kept at `$CA_HOME/blind/outputs/<digest>/`
so a repair compile can revise them as its `baseline/`.
See [Persistent adjustments](../decisions/persistent-adjustments.md).

One interview feeds every profile. Its notes at `$CA_HOME/workspaces/interview/data/persona-interview-notes.md` are a sequence of entries, each beginning with a `## ` heading that names every situation root the posed question tested, whichever profiles those situations belong to. Optional `### Follow-up` subsections belong to the surrounding entry. Entries are appended via `ca-workflow reply` (`interview add` and `interview follow-up` remain for manual maintenance), so the line ranges that evidence, skips, and predictions cite never shift. An entry is filed when any evidence cites it, or when `interview skip` records that it holds nothing to file.

Use `python -m core doctor` to see missing or stale outputs and the next process gate. See [Situations and Compass](situations-and-compass.md).
