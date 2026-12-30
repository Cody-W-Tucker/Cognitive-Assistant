# Stateless library, private prompts repository

## Decision

This repository is a public library that holds functionality only. A person's
private repository takes it as a flake input and holds only finished things they
use: `SOUL.md`, `skills/<slug>/` and experiment records.

Everything that exists to produce those stays in `$CA_HOME`, where the person
chooses how to back it up: interview and blind-test notes, ledgers, human
profiles, candidates, the interaction posture and the alignment spec. The
ledgers cite the notes, so they are kept together.

A finished artifact reaches the prompts repository by publishing, which runs
when every workflow gate passes. It records what it wrote, so it can retire a
skill without touching one written by hand, and it refuses to overwrite a file
that was edited after it was published.

The process prompts stay here: questionnaires, worker instructions and compile
templates are the same for everyone and the workflow cannot run without them.

`lib.artifacts` is replaced by `lib.mkArtifacts`, which takes the root of a
prompts repository and returns its `soul` and `skills`.

The build keeps the `workspaces/` layout under `$CA_HOME`, so the source paths
recorded in the ledgers stay valid, and the skill groups that decide which
profile rebuilds a skill stay out of the published layout. Blind-test digests
use paths relative to `$CA_HOME`. Digests recorded while they used absolute
paths do not match, so those blind test results do not carry over.

Both repositories publish to one Langfuse project. Persona prompts and skills
keep their names and so their version history. Each repository owns its own
entries in the version cache, because a push that replaced the whole cache
removed the other repository's versions from traces.

## Why

The repository was public and tracked one person's profile, which its own
strategy ruled out. Keeping personal output here also meant nobody else could
use the library without carrying it. Ignoring the outputs in git would have
dropped the version history Langfuse publishing depends on.

## Follow-up

Personal agent context moved to the prompts repository after this decision;
at that time the library kept only universal intents. Universal intents
have since moved downstream as well: the library now holds no context
intents, and each prompts repository keeps all of its intents (universal
and personal) in its own `context.json` and `context/` and composes each
client's prompt from those alone. See [Where private and public data live](../src/persona-interview.md#where-private-and-public-data-live) and [Harness
configuration](../../harness/STRATEGY.md).

2026-12-17 follow-up: the Langfuse catalog holds shared skills. The publisher
skips a skill whose frontmatter sets `internal: true`, which marks this
repository's own workflow skills: `persona-interview`, `playbook-coherence`,
`playbook-evaluate`, `playbook-extract` and `playbook-prune`. `research` and
`experiment` and the prompts repository's persona skills still publish, so
their loads link to versions in traces. The playbook product skills now live
in `dev-templates` and are not published from here; giving them a publisher
there is a separate decision. The five internal skills still have catalog
entries from before this boundary; retiring them is a separate step, after
review, and not done by the publisher. Entries with no active publisher that
predate this boundary are inventoried separately.

The prompts repository is now public by choice, so it holds no names or
private details; the word "private" above is the wording at the time of
the decision. Specialist bot profiles under `bots/<name>/` also live
there. See [Where private and public data live](../src/persona-interview.md#where-private-and-public-data-live).

Context intents have since moved under `harness/` in the prompts
repository (`harness/context.json` and `harness/context/`), with the
legacy root layout still supported during the transition. See
[Where private and public data live](../src/persona-interview.md#where-private-and-public-data-live).

2026-12-29 follow-up: a blind-test run or adjustment-coverage review
recorded under an old digest counts as current when the snapshot saved
for that digest holds exactly the current artifacts. The comparison
ignores only the snapshot's retired `workspaces/skills/tools` folder.
An edited, missing or extra artifact still needs a new run or review;
the ledger is not rewritten.

2026-12-30 follow-up: `published.json` is keyed by the primary checkout of
the prompts Git repository, resolved from the common Git directory, so a
linked worktree writes to its own branch under the same publish record and
hand-edit safeguard. Legacy root paths (`SOUL.md` and `skills/...`) are
recognized as the moved `hermes/` paths only when the old target is absent
and the new target matches the recorded digest. A hand-edited published or
retired file still stops publishing; after review, an explicit reconcile
with the exact previous and current digests may update or retire that one
file, and the record itself is never edited by hand.
